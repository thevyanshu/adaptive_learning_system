# Deployment & Execution Guide — Adaptive Learning Platform

This guide explains how to run the full stack locally (CLI, FastAPI backend, Next.js frontend) and how to deploy to **Vercel** with **Cloud PostgreSQL**.

---

## 1. Running Locally

### Prerequisites
- Python 3.12+ (Virtualenv in `.venv/`)
- Node.js 18+ / npm

### Step A: Start the FastAPI Backend
In your first terminal:
```bash
# Activate virtual environment
.venv\Scripts\activate   # Windows
# or source .venv/bin/activate # Linux/Mac

# Run FastAPI backend with Uvicorn
uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be live at: `http://127.0.0.1:8000/docs`

### Step B: Start the Next.js Frontend
In your second terminal:
```bash
cd frontend
npm run dev
```
Open your browser at: `http://localhost:3000`

### Step C: Interactive Terminal CLI (Alternative)
```bash
.venv\Scripts\python -m app.cli
```

---

## 2. Cloud Deployment to Vercel & PostgreSQL

### Required Cloud Accounts & Services:
1. **Groq API Key**:
   - Get a free API key at [console.groq.com](https://console.groq.com)
2. **Cloud PostgreSQL Database**:
   - Create a free serverless PostgreSQL database at:
     - [Neon.tech](https://neon.tech) (Recommended - instant connection string)
     - [Supabase](https://supabase.com)
     - [Vercel Postgres](https://vercel.com/storage/postgres)
   - Connection URL format: `postgresql+asyncpg://user:password@host/dbname?ssl=require`
3. **Vercel Account**:
   - [vercel.com](https://vercel.com)

---

### Step-by-Step Vercel Deployment

#### Option 1: Deploy with Vercel CLI
```bash
# Install Vercel CLI if not already installed
npm i -g vercel

# Login to Vercel
vercel login

# Deploy project
vercel
```

#### Option 2: Deploy via GitHub
1. Push this repository to GitHub.
2. Go to **Vercel Dashboard** $\to$ **New Project** $\to$ Import your GitHub repo.
3. Add the following **Environment Variables** in the Vercel project settings:

| Variable Name | Example Value | Description |
|---|---|---|
| `GROQ_API_KEY` | `gsk_...` | Your Groq Cloud API key |
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@ep-....neon.tech/neondb?ssl=require` | Async PostgreSQL connection string |
| `GROQ_MODEL` | `openai/gpt-oss-120b` or `llama-3.3-70b-versatile` | Groq LLM model |
| `APP_ENV` | `production` | Environment mode |
| `LANGCHAIN_TRACING_V2` | `false` | (Optional) LangSmith observability toggle |
| `NEXT_PUBLIC_API_URL` | `/api` | API base URL |

4. Click **Deploy**. Vercel will build both the Next.js frontend and Python FastAPI serverless functions!

---

## 3. Database Migration in Production

Once your Cloud PostgreSQL database is connected, apply database schema migrations:
```bash
DATABASE_URL="postgresql+asyncpg://user:pass@host/dbname" alembic upgrade head
```
Or run the seed ingestion to load default Python curriculum:
```bash
.venv\Scripts\python -c "import asyncio; from app.db.session import async_session_factory; from app.curriculum.service import CurriculumService; from pathlib import Path; asyncio.run(CurriculumService(async_session_factory()).ingest_course_from_file(Path('data/courses/python.yaml')))"
```
