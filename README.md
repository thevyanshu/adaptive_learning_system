# Adaptive Learning Platform

An intelligent, production-grade adaptive learning system powered by **LangGraph**, **Groq** (`openai/gpt-oss-120b`), **SQLAlchemy 2.0 (Async)**, and **PostgreSQL**.

---

## Architecture Overview

```mermaid
graph TD
    CLI[Terminal CLI / Frontend] -->|REST / Direct| API[FastAPI Gateway]
    API --> Graph[LangGraph Learning Workflow]
    Graph --> LearnerService[Learner State Engine]
    Graph --> CurriculumService[Curriculum & Concept Graph]
    Graph --> AssessmentEngine[Assessment Engine]
    Graph --> GroqLLM[Groq LLM Service]
    LearnerService --> DB[(PostgreSQL / SQLite)]
    CurriculumService --> DB
    AssessmentEngine --> DB
```

---

## Getting Started

### Prerequisites
- Python 3.12+
- (Optional) PostgreSQL 15+ / Docker (defaults to SQLite async for local dev)
- Groq API Key (`GROQ_API_KEY`)

### Installation

1. **Clone and create virtual environment**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # On Windows
   # source .venv/bin/activate # On Linux/macOS
   ```

2. **Install dependencies**:
   ```bash
   pip install -e ".[dev]"
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your GROQ_API_KEY
   ```

4. **Run database migrations**:
   ```bash
   alembic upgrade head
   ```

5. **Run test suite**:
   ```bash
   pytest
   ```

6. **Start local API**:
   ```bash
   uvicorn api.index:app --reload
   ```

---

## Roadmap & Status

See [`adaptive_learning_implementation_roadmap.md`](adaptive_learning_implementation_roadmap.md) for the complete multi-phase execution roadmap.
