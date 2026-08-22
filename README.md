# Adaptive Learning Platform

An intelligent, production-grade adaptive learning system that delivers **AI-driven personalized computer science mastery**. Built with **LangGraph** agent workflows, a **FastAPI** async backend, a **Next.js 14** frontend, **Groq** LLM inference (`openai/gpt-oss-120b`), and **SQLAlchemy 2.0 (Async)** with PostgreSQL / SQLite.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-000000?logo=next.js)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_Workflows-1C3C3C?logo=langchain)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Key Features

| Feature | Description |
|---|---|
| **LangGraph Agentic Workflow** | Multi-node state graph orchestrating Load → Select Concept → Teach → Assess → Evaluate loops with conditional routing |
| **Prerequisite Graph Enforcement** | DAG-validated curriculum ensuring learners master dependencies before progressing |
| **Adaptive Assessment Engine** | Multi-question-type support (MCQ, true/false, short answer) with LLM-powered evaluation and difficulty calibration |
| **Mastery Tracking** | Per-concept Bloom's taxonomy mastery (recall, application, analysis) with confidence and stability metrics |
| **Personalized Content Generation** | LLM-generated lessons tailored to learner history, misconceptions, and preferred teaching strategies |
| **Metacognitive Confidence Calibration** | Tracks and calibrates learner self-assessed confidence against actual performance |
| **Misconception Detection** | Identifies and tracks recurring misconceptions per concept for targeted remediation |
| **Smart Concept Recommender** | Priority-scored recommendations (URGENT → BLOCKED) based on mastery gaps and prerequisites |
| **Learning Session Planner** | Time-budgeted session planning with activity scheduling and progress tracking |
| **Code Evaluation** | Sandboxed Python code execution and assertion-based grading |
| **Interactive Knowledge Graph** | Visual concept map with mastery overlays in the Next.js frontend |

---

## Architecture

```mermaid
graph TD
    subgraph Frontend["Next.js 14 Frontend (TypeScript)"]
        LP[Landing / Course Catalog]
        DP[Dashboard - Progress & Knowledge Graph]
        LR[Learn - Lessons & Quizzes]
    end

    subgraph API["FastAPI Backend (Python 3.12+)"]
        GW[FastAPI Gateway + CORS]
        UR[Users Router]
        CR[Curriculum Router]
        CT[Content Router]
        SR[Sessions Router]
        AR[Assessments Router]
        LRR[Learner Router]
        CDR[Code Router]
    end

    subgraph Core["Domain Services"]
        LS[Learner Service<br/>Mastery · Events · Calibration]
        CS[Curriculum Service<br/>DAG · Ingestion · Recommendations]
        AS[Assessment Service<br/>Generation · Selection · Evaluation]
        CO[Content Service<br/>Personalized Lesson Generation]
        EV[Evaluation Module<br/>A/B Testing · Synthetic Data]
    end

    subgraph Agents["LangGraph Agent Workflow"]
        LG[StateGraph Orchestrator]
        N1[load_learner_state]
        N2[select_concept]
        N3[teach]
        N4[assess]
        N5[evaluate_and_update]
        SG[Subgraphs<br/>Assessment · Diagnostic<br/>Review · Teaching]
    end

    subgraph Infra["Infrastructure"]
        LLM["Groq LLM<br/>(openai/gpt-oss-120b)"]
        DB["PostgreSQL / SQLite<br/>(Async SQLAlchemy 2.0)"]
        MIG[Alembic Migrations]
    end

    LP & DP & LR -->|REST API| GW
    GW --> UR & CR & CT & SR & AR & LRR & CDR
    UR & LRR --> LS
    CR --> CS
    CT --> CO
    SR --> LS & CS
    AR --> AS
    CDR --> AS
    LG --> N1 --> N2 --> N3 --> N4 --> N5
    N5 -->|conditional| N2
    N3 & N4 --> LLM
    CO --> LLM
    AS --> LLM
    LS & CS & AS --> DB
    MIG --> DB
    LG --> SG
```

---

## Project Structure

```
adaptive-learning/
├── app/                          # Python backend application
│   ├── agents/                   # LangGraph workflow engine
│   │   ├── workflow.py           #   StateGraph construction & runner
│   │   ├── nodes.py              #   Graph node implementations
│   │   ├── state.py              #   TypedDict workflow state schema
│   │   └── subgraphs/            #   Assessment, diagnostic, review, teaching subgraphs
│   ├── api/                      # FastAPI application
│   │   ├── main.py               #   App entrypoint, lifespan, middleware, router registration
│   │   └── routers/              #   7 API routers (users, curriculum, content, sessions,
│   │                             #   assessments, learner, code)
│   ├── assessment/               # Assessment engine
│   │   ├── service.py            #   Assessment orchestration (16k+ LOC)
│   │   ├── evaluator.py          #   LLM-powered answer evaluation
│   │   ├── generator.py          #   Question generation
│   │   ├── selector.py           #   Adaptive question selection
│   │   ├── code_evaluator.py     #   Sandboxed code execution
│   │   └── models.py / schemas.py
│   ├── content/                  # AI content generation
│   │   └── service.py            #   Personalized lesson generation via Groq
│   ├── curriculum/               # Curriculum domain
│   │   ├── service.py            #   Course ingestion & DAG validation
│   │   ├── graph.py              #   Prerequisite DAG utilities
│   │   ├── recommender.py        #   Smart concept recommender
│   │   ├── activities.py         #   Learning activity definitions
│   │   ├── taxonomy.py           #   Bloom's taxonomy implementation
│   │   └── models.py / schemas.py / repository.py
│   ├── learner/                  # Learner domain
│   │   ├── service.py            #   User management, mastery updates, event logging
│   │   ├── mastery.py            #   Mastery calculation engine
│   │   ├── calibration.py        #   Metacognitive confidence calibration
│   │   ├── diagnostic.py         #   Diagnostic assessment engine
│   │   ├── misconceptions.py     #   Misconception detection & tracking
│   │   ├── evidence.py           #   Evidence weighting for mastery
│   │   ├── goals.py              #   Learner goal management
│   │   ├── planner.py            #   Learning session planner
│   │   └── models.py / schemas.py / repository.py
│   ├── evaluation/               # System evaluation
│   │   ├── ab_testing.py         #   A/B testing framework
│   │   ├── runner.py             #   Evaluation runner
│   │   └── synthetic.py          #   Synthetic learner data generation
│   ├── llm/                      # LLM client abstraction
│   │   ├── client.py             #   Groq/LangChain client with retry & timeout
│   │   └── schemas.py            #   LLM response schemas
│   ├── db/                       # Database layer
│   │   ├── session.py            #   Async session factory, health checks, init
│   │   └── base.py               #   SQLAlchemy declarative base
│   ├── cli/                      # Interactive terminal CLI
│   └── config.py                 # Pydantic Settings (env-based configuration)
│
├── frontend/                     # Next.js 14 frontend (TypeScript)
│   ├── app/
│   │   ├── page.tsx              #   Landing page / course catalog
│   │   ├── layout.tsx            #   Root layout with global styles
│   │   ├── dashboard/page.tsx    #   Progress dashboard & knowledge graph
│   │   └── learn/[courseId]/     #   Dynamic course learning page
│   ├── components/
│   │   ├── KnowledgeGraph.tsx    #   Interactive concept map visualization
│   │   ├── QuizRunner.tsx        #   Assessment quiz interface
│   │   ├── LessonReader.tsx      #   AI-generated lesson display
│   │   └── DiagnosticModal.tsx   #   Diagnostic assessment modal
│   └── lib/
│       └── api.ts                #   Typed API client (fetch-based)
│
├── api/                          # Vercel serverless function entrypoint
│   └── index.py                  #   Re-exports FastAPI app for Vercel
│
├── data/                         # Curriculum & question data
│   ├── courses/python.yaml       #   Python course definition (topics, concepts, prerequisites)
│   └── questions/python_questions.yaml  # Question bank
│
├── scripts/                      # Utility scripts
│   ├── ingest_course.py          #   Course ingestion CLI script
│   └── reset_db_and_seed.py      #   Database reset & seed script
│
├── tests/                        # Comprehensive test suite
│   ├── unit/                     #   35 unit test files
│   ├── integration/              #   8 integration test files
│   ├── evals/                    #   LLM evaluation tests
│   ├── evaluation/               #   System evaluation tests
│   ├── api/                      #   API endpoint tests
│   └── conftest.py               #   Shared fixtures & test configuration
│
├── alembic/                      # Database migration scripts
├── alembic.ini                   # Alembic configuration
├── pyproject.toml                # Python project config, dependencies, tooling
├── requirements.txt              # Pip requirements (production)
├── vercel.json                   # Vercel deployment configuration
├── DEPLOYMENT.md                 # Detailed deployment & execution guide
└── .env.example                  # Environment variable template
```

---

## Getting Started

### Prerequisites

- **Python 3.12+**
- **Node.js 18+** / npm
- **Groq API Key** — get one free at [console.groq.com](https://console.groq.com)
- *(Optional)* PostgreSQL 15+ — defaults to SQLite (async) for local development

### 1. Clone & Set Up Python Environment

```bash
git clone https://github.com/your-org/adaptive-learning-platform.git
cd adaptive-learning-platform

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Python Dependencies

```bash
# Production + dev dependencies
pip install -e ".[dev]"

# Or using requirements.txt (production only)
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your values:

| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | *(required)* | Your Groq Cloud API key |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq LLM model identifier |
| `DATABASE_URL` | `sqlite+aiosqlite:///./adaptive_learning.db` | Async DB connection string |
| `APP_ENV` | `development` | Environment (`development` / `testing` / `production`) |
| `DEBUG` | `true` | Debug mode toggle |
| `LANGCHAIN_TRACING_V2` | `false` | Enable LangSmith observability |
| `LANGCHAIN_API_KEY` | *(optional)* | LangSmith API key |

### 4. Run Database Migrations & Seed Data

```bash
# Apply schema migrations
alembic upgrade head

# Seed the Python course curriculum
python -c "
import asyncio
from app.db.session import async_session_factory
from app.curriculum.service import CurriculumService
from pathlib import Path

async def seed():
    async with async_session_factory() as session:
        svc = CurriculumService(session)
        await svc.ingest_course_from_file(Path('data/courses/python.yaml'))
        await session.commit()

asyncio.run(seed())
"
```

### 5. Start the Backend (FastAPI)

```bash
uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

- API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### 6. Start the Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### 7. *(Alternative)* Interactive Terminal CLI

```bash
python -m app.cli
```

---

## API Reference

All endpoints are prefixed with `/api`. Interactive documentation is available at `/docs` (Swagger UI) when the server is running.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | System health check (DB status, version, environment) |
| `POST` | `/api/users` | Register or retrieve a user |
| `GET` | `/api/curriculum/courses` | List all available courses |
| `GET` | `/api/curriculum/courses/:id` | Get course details with topics & concepts |
| `GET` | `/api/curriculum/courses/:id/recommendations` | Smart concept recommendations for a user |
| `POST` | `/api/content/lesson` | Generate a personalized AI lesson for a concept |
| `POST` | `/api/sessions/plan` | Plan a time-budgeted learning session |
| `POST` | `/api/sessions/:id/complete_activity` | Mark a session activity as completed |
| `GET` | `/api/learner/:userId/progress/:courseId` | Get per-concept mastery progress |
| `POST` | `/api/assessments/start` | Start an adaptive assessment attempt |
| `POST` | `/api/assessments/:attemptId/answer/:questionId` | Submit an answer for evaluation |
| `POST` | `/api/code/evaluate` | Evaluate Python code against test assertions |

---

## Testing

The project has a comprehensive test suite with **35 unit tests** and **8 integration tests** covering all domain services, API endpoints, workflow execution, and database interactions.

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=term-missing

# Run unit tests only
pytest tests/unit/

# Run integration tests only
pytest tests/integration/

# Run a specific test file
pytest tests/unit/test_workflow.py -v
```

---

## LangGraph Workflow

The core learning engine is a **LangGraph StateGraph** that orchestrates the adaptive learning loop:

```mermaid
stateDiagram-v2
    [*] --> load_learner_state
    load_learner_state --> select_concept
    select_concept --> teach : concept available
    select_concept --> [*] : all mastered / max steps
    teach --> assess
    assess --> evaluate_and_update
    evaluate_and_update --> select_concept : continue learning
    evaluate_and_update --> [*] : session complete
```

**Nodes:**
1. **`load_learner_state`** — Hydrates user profile, concept states, and learning history from the database
2. **`select_concept`** — Picks the next optimal concept using the recommendation engine (prerequisite-aware, priority-scored)
3. **`teach`** — Generates a personalized lesson via the Groq LLM, adapted to the learner's history and misconceptions
4. **`assess`** — Selects or generates an adaptive question calibrated to the learner's current mastery level
5. **`evaluate_and_update`** — Evaluates the response, updates Bloom's taxonomy mastery scores, logs learning events, and adjusts confidence calibration

**Subgraphs:** Specialized sub-workflows for assessment sequences, diagnostic testing, review cycles, and multi-strategy teaching.

---

## Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | Async REST API framework |
| [LangGraph](https://langchain-ai.github.io/langgraph/) | Stateful agentic workflow orchestration |
| [LangChain + langchain-groq](https://python.langchain.com/) | LLM abstraction & Groq provider |
| [Groq Cloud](https://groq.com/) | Ultra-fast LLM inference (`openai/gpt-oss-120b`) |
| [SQLAlchemy 2.0 (Async)](https://www.sqlalchemy.org/) | Async ORM with repository pattern |
| [Alembic](https://alembic.sqlalchemy.org/) | Database schema migrations |
| [Pydantic v2](https://docs.pydantic.dev/) | Data validation, serialization, settings management |
| [Tenacity](https://tenacity.readthedocs.io/) | Retry logic with exponential backoff |

### Frontend
| Technology | Purpose |
|---|---|
| [Next.js 14](https://nextjs.org/) | React framework with App Router |
| [TypeScript](https://www.typescriptlang.org/) | Type-safe frontend development |
| [Tailwind CSS](https://tailwindcss.com/) | Utility-first styling |
| [Lucide React](https://lucide.dev/) | Icon library |
| [Vitest](https://vitest.dev/) | Frontend unit testing |

### DevOps & Tooling
| Technology | Purpose |
|---|---|
| [Ruff](https://docs.astral.sh/ruff/) | Python linting & formatting |
| [mypy](https://mypy-lang.org/) | Static type checking |
| [pytest](https://pytest.org/) | Testing framework (async support) |
| [Vercel](https://vercel.com/) | Deployment (serverless functions + Next.js) |

---

## Deployment

This project is configured for **Vercel** deployment with the Python backend running as serverless functions and the Next.js frontend built statically.

For complete deployment instructions including cloud PostgreSQL setup, Vercel CLI deployment, and environment variable configuration, see **[`DEPLOYMENT.md`](DEPLOYMENT.md)**.

**Quick deploy:**

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

Required environment variables for production:

| Variable | Example |
|---|---|
| `GROQ_API_KEY` | `gsk_...` |
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@host/db?ssl=require` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `APP_ENV` | `production` |
| `NEXT_PUBLIC_API_URL` | `/api` |

---

## License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).
