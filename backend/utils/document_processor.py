"""
utils/document_processor.py
────────────────────────────
Ingests uploaded files → extracts raw text → splits into overlapping chunks.

Key fix: page_num is NOT included in metadata for non-PDF files (avoids
sending None to ChromaDB which rejects it). For PDFs, page numbers are
always integers so they are safe to include.
"""
import io
import uuid
import logging
import pandas as pd

logger = logging.getLogger(__name__)


def _split_text(text: str, chunk_size: int = 1000, overlap: int = 100) -> list[str]:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
    )
    return [c.strip() for c in splitter.split_text(text) if len(c.strip()) > 40]


def _extract_pdf(file_bytes: bytes) -> list[dict]:
    import PyPDF2
    pages = []
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({"text": text, "page_num": i + 1})
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
    return pages


def _extract_docx(file_bytes: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _extract_txt(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace")


def _extract_csv(file_bytes: bytes) -> list[str]:
    df = pd.read_csv(io.BytesIO(file_bytes), dtype=str).fillna("")
    cols_lower = {c.lower(): c for c in df.columns}
    q_col = next((cols_lower[k] for k in ("question", "q") if k in cols_lower), None)
    a_col = next((cols_lower[k] for k in ("answer", "a", "response") if k in cols_lower), None)
    chunks = []
    for _, row in df.iterrows():
        if q_col and a_col:
            text = f"Q: {row[q_col]}\nA: {row[a_col]}"
        else:
            text = " | ".join(str(v) for v in row.values if str(v).strip())
        if len(text.strip()) > 20:
            chunks.append(text.strip())
    return chunks


def process_document(
    file_bytes: bytes,
    filename: str,
    document_id: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 100,
) -> list[dict]:
    """
    Returns list of chunk dicts:
    {
      "text": str,
      "metadata": {
          "document_id": str,
          "filename": str,
          "file_type": str,
          "chunk_index": int,
          # page_num only included for PDF (always an int, never None)
      }
    }
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"
    logger.info(f"Processing '{filename}' ({ext}) id={document_id}")

    if ext == "pdf":
        # PDF: include page_num (always an int — safe for ChromaDB)
        pages = _extract_pdf(file_bytes)
        result = []
        idx = 0
        for page in pages:
            sub_chunks = _split_text(page["text"], chunk_size, chunk_overlap)
            for chunk in sub_chunks:
                result.append({
                    "text": chunk,
                    "metadata": {
                        "document_id": document_id,
                        "filename": filename,
                        "file_type": ext,
                        "chunk_index": idx,
                        "page_num": page["page_num"],  # always int for PDF
                    },
                })
                idx += 1
        return result

    elif ext == "docx":
        raw_chunks = _split_text(_extract_docx(file_bytes), chunk_size, chunk_overlap)

    elif ext == "txt":
        raw_chunks = _split_text(_extract_txt(file_bytes), chunk_size, chunk_overlap)

    elif ext == "csv":
        raw_chunks = _extract_csv(file_bytes)

    else:
        logger.warning(f"Unknown type '{ext}', attempting plain-text extraction")
        raw_chunks = _split_text(_extract_txt(file_bytes), chunk_size, chunk_overlap)

    # For non-PDF: NO page_num field (avoids None in ChromaDB metadata)
    return [
        {
            "text": chunk,
            "metadata": {
                "document_id": document_id,
                "filename": filename,
                "file_type": ext,
                "chunk_index": i,
                # page_num intentionally omitted for non-PDF
            },
        }
        for i, chunk in enumerate(raw_chunks)
    ]
