"""
verify_setup.py
───────────────
Run this script to verify your backend environment is configured correctly
BEFORE starting the server. Catches the most common setup mistakes.

Usage:
    python verify_setup.py
"""
import sys
import os

print("\n" + "═" * 60)
print("  Autonomous Support Copilot – Setup Verification")
print("═" * 60)

errors = []
warnings = []
ok_items = []

# ── 1. Python version ──────────────────────────────────────────────────────
py = sys.version_info
if py.major == 3 and py.minor >= 11:
    ok_items.append(f"Python {py.major}.{py.minor}.{py.micro}")
elif py.major == 3 and py.minor >= 9:
    warnings.append(f"Python {py.major}.{py.minor} – works but 3.11+ is recommended")
else:
    errors.append(f"Python {py.major}.{py.minor} – Python 3.11+ required")

# ── 2. Environment file ────────────────────────────────────────────────────
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    ok_items.append(".env file found")
else:
    errors.append(".env file missing  →  run: cp .env.example .env")

# ── 3. Required packages ───────────────────────────────────────────────────
required_packages = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("sqlalchemy", "sqlalchemy"),
    ("pydantic", "pydantic"),
    ("pydantic_settings", "pydantic-settings"),
    ("groq", "groq"),
    ("chromadb", "chromadb"),
    ("sentence_transformers", "sentence-transformers"),
    ("langchain", "langchain"),
    ("PyPDF2", "PyPDF2"),
    ("docx", "python-docx"),
    ("jose", "python-jose"),
    ("passlib", "passlib"),
]

missing_packages = []
for module, package in required_packages:
    try:
        __import__(module)
        ok_items.append(f"Package: {package}")
    except ImportError:
        missing_packages.append(package)

if missing_packages:
    errors.append(
        f"Missing packages: {', '.join(missing_packages)}\n"
        f"    → Run: pip install -r requirements.txt"
    )

# ── 4. Groq API key ────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_key and groq_key != "your_groq_api_key_here" and len(groq_key) > 10:
        ok_items.append("GROQ_API_KEY is set")
    else:
        errors.append(
            "GROQ_API_KEY not set or still placeholder\n"
            "    → Get a free key at https://console.groq.com\n"
            "    → Add to .env:  GROQ_API_KEY=gsk_..."
        )
except ImportError:
    errors.append("python-dotenv not installed  →  pip install python-dotenv")

# ── 5. SECRET_KEY ─────────────────────────────────────────────────────────
secret = os.getenv("SECRET_KEY", "")
if secret and secret not in ("change-this-in-production", "your_super_secret_key_change_this_in_production"):
    ok_items.append("SECRET_KEY is set")
else:
    warnings.append(
        "SECRET_KEY is default/missing\n"
        "    → Generate one: python -c \"import secrets; print(secrets.token_hex(32))\"\n"
        "    → Add to .env: SECRET_KEY=<generated_value>"
    )

# ── 6. Groq connectivity ──────────────────────────────────────────────────
if groq_key and groq_key != "your_groq_api_key_here":
    try:
        from groq import Groq
        client = Groq(api_key=groq_key)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": "Reply with one word: working"}],
            max_tokens=5,
        )
        ok_items.append("Groq API connection successful ✓")
    except Exception as e:
        errors.append(f"Groq API connection failed: {e}\n    → Check your API key")

# ── 7. Sentence-transformers model ────────────────────────────────────────
try:
    print("\n  Checking sentence-transformers model (may download ~80 MB on first run)…")
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    vec = model.encode(["test"])
    if len(vec[0]) == 384:
        ok_items.append("Embedding model (all-MiniLM-L6-v2) loaded, dim=384")
    else:
        warnings.append(f"Embedding model loaded but unexpected dim: {len(vec[0])}")
except Exception as e:
    errors.append(f"sentence-transformers error: {e}")

# ── 8. ChromaDB ────────────────────────────────────────────────────────────
try:
    import chromadb, tempfile
    client = chromadb.PersistentClient(path=tempfile.mkdtemp())
    col = client.create_collection("test_col")
    col.add(ids=["1"], documents=["hello world"], metadatas=[{"test": "1"}])
    res = col.query(query_texts=["hello"], n_results=1)
    assert len(res["documents"][0]) == 1
    ok_items.append("ChromaDB working")
except Exception as e:
    errors.append(f"ChromaDB error: {e}")

# ── Results ────────────────────────────────────────────────────────────────
print(f"\n  ✅ Passed ({len(ok_items)})")
for item in ok_items:
    print(f"     ✓  {item}")

if warnings:
    print(f"\n  ⚠️  Warnings ({len(warnings)})")
    for w in warnings:
        print(f"     ⚠  {w}")

if errors:
    print(f"\n  ❌ Errors ({len(errors)})  –  fix these before starting the server")
    for e in errors:
        print(f"     ✗  {e}")
    print("\n" + "═" * 60 + "\n")
    sys.exit(1)
else:
    print("\n  🚀 All checks passed! You're ready to start the server.")
    print("     Run: uvicorn main:app --reload --port 8000")

print("\n" + "═" * 60 + "\n")
