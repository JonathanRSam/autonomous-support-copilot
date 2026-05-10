# 🤖 Autonomous Customer Support Copilot

A production-grade AI support system that lets SaaS and fintech companies reduce support workload by ~30% through intelligent ticket resolution, knowledge-base-grounded answers, auto-escalation, and a self-improving feedback learning loop.

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Backend API | FastAPI (Python) | Async, fast, auto-generates Swagger docs |
| LLM | Groq (Llama 3.1 70B) | Free tier, extremely fast inference |
| Embeddings | sentence-transformers (local) | No API key, runs anywhere |
| Vector Store | ChromaDB | Embedded, no external service |
| Database | SQLite (→ PostgreSQL for scale) | Zero-config for dev/portfolio |
| Frontend | React + Vite | Industry standard SPA |
| Charts | Recharts | React-native chart library |
| Deployment | Railway (backend) + Vercel (frontend) | Both have generous free tiers |

---

## Architecture

```
Customer Browser
     │
     ▼
React Frontend (Vercel)
     │  POST /api/chat/message
     ▼
FastAPI Backend (Railway)
     │
     ├─► Intent Classifier  (Groq Llama 3.1 8B - fast)
     │         │
     │         ▼
     ├─► Escalation Check
     │         │ (if not escalating)
     │         ▼
     ├─► RAG Pipeline
     │    ├─ Embed query  (sentence-transformers, local)
     │    ├─ Retrieve top-K chunks  (ChromaDB cosine similarity)
     │    └─ Re-rank by feedback weight  (learning loop)
     │         │
     │         ▼
     ├─► Response Generator  (Groq Llama 3.1 70B + context)
     │
     └─► SQLite  (conversations, messages, feedback, metrics)
```

---

## Prerequisites

Before you start, install these tools on your computer:

1. **Python 3.11** — https://www.python.org/downloads/
   - After installing, verify: `python --version`
   
2. **Node.js 20+** — https://nodejs.org/
   - After installing, verify: `node --version` and `npm --version`

3. **Git** — https://git-scm.com/downloads
   - After installing, verify: `git --version`

4. **A free Groq API key** — https://console.groq.com
   - Sign up for free → Dashboard → API Keys → Create new key
   - Copy the key (starts with `gsk_...`)

---

## Part 1 — Local Setup (Development)

### Step 1 — Download and open the project

Unzip the project folder. Open your terminal (Command Prompt / Terminal) and navigate into it:

```bash
cd autonomous-support-copilot
```

Confirm your folder structure looks like this:
```
autonomous-support-copilot/
├── backend/
├── frontend/
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

### Step 2 — Backend Setup

**2a. Navigate to the backend folder:**
```bash
cd backend
```

**2b. Create a Python virtual environment:**
```bash
# On Windows:
python -m venv venv
venv\Scripts\activate

# On Mac/Linux:
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt. This means the virtual environment is active.

**2c. Install all Python dependencies:**
```bash
pip install -r requirements.txt
```

This will take 3-5 minutes the first time — it's installing FastAPI, sentence-transformers, ChromaDB, Groq, and all other packages.

**2d. Create your environment file:**
```bash
# On Windows:
copy .env.example .env

# On Mac/Linux:
cp .env.example .env
```

**2e. Open `.env` in any text editor and fill in your values:**
```
GROQ_API_KEY=gsk_your_key_here          ← paste your Groq key
SECRET_KEY=any_long_random_string_here  ← generate one with: python -c "import secrets; print(secrets.token_hex(32))"
DATABASE_URL=sqlite:///./support_copilot.db
ALLOWED_ORIGINS=http://localhost:5173
```

**2f. Start the backend server:**
```bash
uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Creating database tables…
INFO:     Database ready.
INFO:     Pre-loading sentence-transformer embedding model…
INFO:     Embedding model loaded.
INFO:     🚀 Autonomous Support Copilot backend is ready.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

> ⚠️ The first time you run this, it will download the `all-MiniLM-L6-v2` embedding model (~80 MB). This only happens once.

**2g. Open a second terminal** (keep the backend running) and seed the demo data:
```bash
# Make sure you're in the backend/ folder with venv active
cd backend
source venv/bin/activate   # (or venv\Scripts\activate on Windows)
python seed_data.py
```

You should see:
```
✅  Demo seed complete!
    Company   : TechFlow SaaS (ID: 1)
    Admin login: admin@techflow.com / demo1234
    Chat widget: http://localhost:5173/?company_id=1
```

**2h. Test the API is working:**

Open your browser and go to: http://localhost:8000/docs

You'll see the full Swagger UI with all endpoints documented. You can test them directly here.

---

### Step 3 — Frontend Setup

**3a. Open a new terminal** and navigate to the frontend folder:
```bash
cd autonomous-support-copilot/frontend
```

**3b. Create your environment file:**
```bash
# Windows:
copy .env.example .env

# Mac/Linux:
cp .env.example .env
```

The default `.env` has `VITE_API_URL=http://localhost:8000` which points to your local backend. Leave it as-is for now.

**3c. Install Node dependencies:**
```bash
npm install
```

**3d. Start the React development server:**
```bash
npm run dev
```

You should see:
```
  VITE v6.0.1  ready in 420 ms
  ➜  Local:   http://localhost:5173/
```

---

### Step 4 — Test the full system locally

Open your browser and try these URLs:

| URL | What you'll see |
|---|---|
| http://localhost:5173/?company_id=1 | Customer chat widget (TechFlow demo) |
| http://localhost:5173/admin | Admin dashboard login |
| http://localhost:8000/docs | FastAPI Swagger documentation |

**Test the chat widget:**
1. Go to http://localhost:5173/?company_id=1
2. Type: *"How do I reset my password?"*
3. The AI will answer using the knowledge base
4. Click thumbs up/down to test the feedback loop

**Test the admin dashboard:**
1. Go to http://localhost:5173/admin
2. Login: `admin@techflow.com` / `demo1234`
3. Upload a PDF or TXT file in the Knowledge Base tab
4. Configure your bot persona in Settings
5. View Analytics after a few conversations

---

## Part 2 — Deploying to the Internet

You will deploy:
- **Backend → Railway** (free tier)
- **Frontend → Vercel** (free tier)

Both require a **GitHub account**. If you don't have one, create one at https://github.com

---

### Step 5 — Push code to GitHub

**5a. Create a new GitHub repository:**
1. Go to https://github.com/new
2. Name it `autonomous-support-copilot`
3. Set to Public
4. Do NOT initialise with README (we already have one)
5. Click "Create repository"

**5b. Push your code:**
```bash
# From the root of the project (autonomous-support-copilot/)
git init
git add .
git commit -m "Initial commit: Autonomous Support Copilot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/autonomous-support-copilot.git
git push -u origin main
```

---

### Step 6 — Deploy Backend to Railway

**6a. Sign up / log in at https://railway.app** (free with GitHub)

**6b. Create a new project:**
1. Click "New Project"
2. Choose "Deploy from GitHub repo"
3. Connect your GitHub account and select your `autonomous-support-copilot` repo
4. Railway will detect the `Dockerfile` automatically

**6c. Set environment variables:**

In Railway, go to your service → Variables tab → Add all these:

| Variable | Value |
|---|---|
| `GROQ_API_KEY` | your Groq key (`gsk_...`) |
| `SECRET_KEY` | a random 64-character string |
| `DATABASE_URL` | `sqlite:////app/data/support_copilot.db` |
| `CHROMA_PERSIST_DIR` | `/app/data/chroma_db` |
| `ALLOWED_ORIGINS` | `https://your-app.vercel.app` *(fill in after Step 7)* |

**6d. Add a persistent volume** (so data survives restarts):
1. Railway service → Settings → Volumes
2. Mount path: `/app/data`
3. Size: 1 GB (free tier)

**6e. Deploy:**
Railway will automatically build and deploy from your Dockerfile. Watch the build logs.

When successful, you'll see a URL like `https://autonomous-support-copilot-production.up.railway.app`

**6f. Copy that Railway URL** — you'll need it in the next step.

**6g. Seed the demo data on Railway:**

In Railway, go to your service → Terminal (or Shell) tab:
```bash
python seed_data.py
```

---

### Step 7 — Deploy Frontend to Vercel

**7a. Sign up / log in at https://vercel.com** (free with GitHub)

**7b. Import your project:**
1. Click "Add New" → Project
2. Import from GitHub → select `autonomous-support-copilot`
3. **Root Directory**: Change to `frontend`
4. **Framework Preset**: Vite (auto-detected)

**7c. Add environment variables** before deploying:

| Variable | Value |
|---|---|
| `VITE_API_URL` | your Railway backend URL (e.g. `https://autonomous-support-copilot-production.up.railway.app`) |
| `VITE_DEFAULT_COMPANY_ID` | `1` |

**7d. Click Deploy.** Vercel will run `npm run build` and deploy in ~60 seconds.

You'll get a URL like: `https://autonomous-support-copilot.vercel.app`

---

### Step 8 — Connect everything

**8a. Update Railway CORS:**
Go back to Railway → Variables → Update `ALLOWED_ORIGINS` to your Vercel URL:
```
ALLOWED_ORIGINS=https://autonomous-support-copilot.vercel.app
```
Railway will auto-redeploy.

**8b. Final test — everything deployed:**

| URL | What you'll see |
|---|---|
| `https://your-app.vercel.app/?company_id=1` | Live chat widget |
| `https://your-app.vercel.app/admin` | Admin dashboard |
| `https://your-backend.railway.app/docs` | API documentation |

---

## Part 3 — Making Changes

### To update any backend code:
1. Make your changes in the `backend/` folder
2. Commit and push:
```bash
git add .
git commit -m "Update: describe your change"
git push
```
Railway auto-deploys on every push.

### To update frontend:
Same process — push to GitHub, Vercel auto-deploys.

### To update via Claude (just copy-paste):
Tell me exactly what to change. I'll give you the updated file content. You then:
1. Replace the file on your computer
2. `git add . && git commit -m "update" && git push`

---

## Project Structure Reference

```
autonomous-support-copilot/
│
├── backend/
│   ├── main.py                   ← FastAPI app entry point
│   ├── config.py                 ← All settings (env vars)
│   ├── requirements.txt
│   ├── seed_data.py              ← Populate demo company + KB
│   │
│   ├── api/
│   │   ├── chat.py               ← /api/chat/* (main pipeline)
│   │   ├── admin.py              ← /api/admin/* (company mgmt)
│   │   └── analytics.py          ← /api/analytics/*
│   │
│   ├── core/
│   │   ├── llm.py                ← Groq API client
│   │   ├── rag.py                ← ChromaDB retrieval + feedback weights
│   │   └── escalation.py        ← Escalation decision engine
│   │
│   ├── db/
│   │   ├── database.py           ← SQLAlchemy engine + session
│   │   └── models.py             ← All ORM table definitions
│   │
│   ├── models/
│   │   └── schemas.py            ← Pydantic request/response models
│   │
│   └── utils/
│       ├── auth.py               ← JWT + password hashing
│       └── document_processor.py ← PDF/DOCX/TXT/CSV → chunks
│
└── frontend/
    ├── src/
    │   ├── App.jsx               ← Root router
    │   ├── services/api.js       ← All HTTP calls
    │   ├── hooks/useChat.js      ← Chat state management
    │   └── components/
    │       ├── ChatWindow.jsx    ← Customer-facing chat UI
    │       ├── MessageBubble.jsx ← Individual message + feedback
    │       ├── AdminPanel.jsx    ← Admin dashboard shell
    │       ├── Sidebar.jsx       ← Navigation sidebar
    │       ├── KnowledgeBaseUploader.jsx
    │       ├── AnalyticsDashboard.jsx
    │       ├── ConfigSettings.jsx
    │       └── LoginPage.jsx
    └── public/
```

---

## Key ML/AI Concepts Used

| Concept | Where | How |
|---|---|---|
| **RAG** (Retrieval-Augmented Generation) | `core/rag.py` | Embed query → find top-K similar chunks → inject as LLM context |
| **Dense Retrieval** | `core/rag.py` | sentence-transformers cosine similarity in ChromaDB |
| **Zero-shot Classification** | `core/llm.py` | LLM classifies intent without training data |
| **Feedback-weighted Re-ranking** | `core/rag.py` | Chunks that led to good responses get higher scores over time |
| **Prompt Engineering** | `core/llm.py` | System prompts for consistent, on-brand responses |
| **Multi-tenant Isolation** | `core/rag.py` | Per-company ChromaDB collections |
| **Context Window Management** | `api/chat.py` | Rolling history (last 6 messages) to avoid token limits |

---

## Troubleshooting

**"GROQ_API_KEY not set"**
→ Make sure you copied `.env.example` to `.env` and filled in your key.

**Backend starts but model download hangs**
→ The sentence-transformer model (~80 MB) downloads on first run. Wait 2-3 minutes with a good internet connection.

**Frontend shows "Failed to connect"**
→ Make sure the backend is running on port 8000 AND the `VITE_API_URL` in `.env` is correct.

**Railway deploy fails**
→ Check the build logs. Common issue: environment variables not set before deploying.

**ChromaDB error on Railway**
→ Make sure you added the persistent volume mounted at `/app/data`.

**"Company not found"**
→ Run `python seed_data.py` to create the demo company.
