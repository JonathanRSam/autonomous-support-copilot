"""
core/rag.py
───────────
RAG pipeline with ChromaDB + sentence-transformers.

Key fix: ChromaDB does not accept None as a metadata value.
All None values are converted to empty string "" before inserting.
"""
import logging
import uuid
import chromadb
from chromadb.utils import embedding_functions
from config import settings

logger = logging.getLogger(__name__)


def _sanitize_metadata(meta: dict) -> dict:
    """
    ChromaDB only accepts str, int, float, or bool metadata values.
    Convert None → "" and any other unexpected types → str.
    """
    clean = {}
    for k, v in meta.items():
        if v is None:
            clean[k] = ""
        elif isinstance(v, (str, int, float, bool)):
            clean[k] = v
        else:
            clean[k] = str(v)
    return clean


class RAGPipeline:
    def __init__(self):
        self.chroma = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        self.embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.EMBEDDING_MODEL
        )
        logger.info(f"RAG pipeline ready | model: {settings.EMBEDDING_MODEL}")

    def _collection(self, company_id: int):
        return self.chroma.get_or_create_collection(
            name=f"company_{company_id}",
            embedding_function=self.embed_fn,
            metadata={"hnsw:space": "cosine"},
        )

    # ── Indexing ──────────────────────────────────────────────────────────────

    def add_chunks(self, company_id: int, chunks: list[dict]) -> int:
        if not chunks:
            return 0

        collection = self._collection(company_id)
        ids, documents, metadatas = [], [], []

        for chunk in chunks:
            chunk_id = str(uuid.uuid4())
            # Sanitize metadata — ChromaDB rejects None values
            meta = _sanitize_metadata(chunk["metadata"])
            meta["feedback_weight"] = "1.0"
            meta["company_id"] = str(company_id)

            ids.append(chunk_id)
            documents.append(chunk["text"])
            metadatas.append(meta)

        try:
            collection.add(ids=ids, documents=documents, metadatas=metadatas)
            logger.info(f"Indexed {len(chunks)} chunks for company {company_id}")
            return len(chunks)
        except Exception as e:
            logger.error(f"ChromaDB add error: {e}")
            raise

    # ── Retrieval with feedback-weighted re-ranking ───────────────────────────

    def retrieve(self, company_id: int, query: str, top_k: int = None) -> list[dict]:
        top_k = top_k or settings.RAG_TOP_K
        collection = self._collection(company_id)
        total = collection.count()
        if total == 0:
            return []

        n_candidates = min(top_k * 3, total)
        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_candidates,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(f"ChromaDB query error: {e}")
            return []

        chunks = []
        for i, doc_text in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i]
            distance = results["distances"][0][i]
            similarity = max(0.0, 1.0 - distance)
            weight = float(meta.get("feedback_weight", "1.0"))
            adjusted_score = similarity * weight
            chunks.append({
                "id": results["ids"][0][i],
                "text": doc_text,
                "metadata": meta,
                "similarity": round(similarity, 4),
                "score": round(adjusted_score, 4),
            })

        chunks.sort(key=lambda x: x["score"], reverse=True)
        return chunks[:top_k]

    # ── Feedback learning loop ────────────────────────────────────────────────

    def apply_feedback(self, company_id: int, chunk_ids: list[str], positive: bool) -> None:
        if not chunk_ids:
            return
        collection = self._collection(company_id)
        factor = 1.1 if positive else 0.93

        for chunk_id in chunk_ids:
            try:
                result = collection.get(ids=[chunk_id], include=["metadatas"])
                if not result["metadatas"]:
                    continue
                meta = result["metadatas"][0].copy()
                old_weight = float(meta.get("feedback_weight", "1.0"))
                new_weight = round(min(max(old_weight * factor, 0.5), 2.0), 4)
                meta["feedback_weight"] = str(new_weight)
                collection.update(ids=[chunk_id], metadatas=[meta])
            except Exception as e:
                logger.warning(f"Chunk {chunk_id} weight update failed: {e}")

        logger.info(
            f"Feedback ({'boost' if positive else 'reduce'}) applied to "
            f"{len(chunk_ids)} chunks for company {company_id}"
        )

    # ── Document management ───────────────────────────────────────────────────

    def delete_document(self, company_id: int, document_id: str) -> int:
        collection = self._collection(company_id)
        try:
            results = collection.get(where={"document_id": document_id})
            if results["ids"]:
                collection.delete(ids=results["ids"])
                return len(results["ids"])
        except Exception as e:
            logger.error(f"Delete document error: {e}")
        return 0

    def get_chunk_count(self, company_id: int) -> int:
        try:
            return self._collection(company_id).count()
        except Exception:
            return 0

    def get_top_documents(self, company_id: int, limit: int = 5) -> list[dict]:
        collection = self._collection(company_id)
        try:
            all_chunks = collection.get(include=["metadatas"])
            if not all_chunks["metadatas"]:
                return []

            doc_weights: dict[str, list[float]] = {}
            doc_names: dict[str, str] = {}
            for meta in all_chunks["metadatas"]:
                doc_id = meta.get("document_id", "unknown")
                weight = float(meta.get("feedback_weight", "1.0"))
                doc_weights.setdefault(doc_id, []).append(weight)
                doc_names[doc_id] = meta.get("filename", "Unknown")

            results = [
                {
                    "document_id": doc_id,
                    "filename": doc_names[doc_id],
                    "chunk_count": len(weights),
                    "avg_weight": round(sum(weights) / len(weights), 3),
                }
                for doc_id, weights in doc_weights.items()
            ]
            results.sort(key=lambda x: x["avg_weight"], reverse=True)
            return results[:limit]
        except Exception as e:
            logger.error(f"get_top_documents error: {e}")
            return []


rag_pipeline = RAGPipeline()
