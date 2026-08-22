# Adaptive Learning Platform — Implementation Roadmap

## Status Legend

Use exactly one of these status values for every task:

- `PENDING`
- `IN_PROGRESS`
- `DONE`

---

# PHASE 0 — Foundation

## 0.1 Project Setup

- [x] `DONE` Initialize Python 3.12 project
- [x] `DONE` Add `pyproject.toml`
- [x] `DONE` Configure dependency management
- [x] `DONE` Add FastAPI
- [x] `DONE` Add LangGraph
- [x] `DONE` Add LangChain / Groq integration
- [x] `DONE` Add SQLAlchemy
- [x] `DONE` Add PostgreSQL driver
- [x] `DONE` Add Pydantic / Pydantic Settings
- [x] `DONE` Add pytest
- [x] `DONE` Add Ruff / formatter / linting
- [x] `DONE` Add `.env.example`
- [x] `DONE` Add `.gitignore`
- [x] `DONE` Create base repository structure

### Expected structure

```text
adaptive-learning/
├── api/
│   └── index.py
├── app/
│   ├── agents/
│   ├── learner/
│   ├── curriculum/
│   ├── assessment/
│   ├── content/
│   ├── db/
│   ├── llm/
│   └── cli/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── evals/
│   └── fixtures/
├── scripts/
├── pyproject.toml
├── vercel.json
├── .env.example
└── README.md
```

## 0.2 Configuration

- [x] `DONE` Add `GROQ_API_KEY`
- [x] `DONE` Add `GROQ_MODEL=openai/gpt-oss-120b`
- [x] `DONE` Add `DATABASE_URL`
- [x] `DONE` Add optional LangSmith configuration
- [x] `DONE` Centralize settings using Pydantic Settings
- [x] `DONE` Ensure secrets are never hard-coded

## 0.3 Database Foundation

- [x] `DONE` Configure PostgreSQL connection
- [x] `DONE` Configure SQLAlchemy
- [x] `DONE` Add database session management
- [x] `DONE` Add migration tooling
- [x] `DONE` Create initial migration
- [x] `DONE` Add database health check

## 0.4 LLM Foundation

- [x] `DONE` Implement Groq client wrapper
- [x] `DONE` Configure `openai/gpt-oss-120b`
- [x] `DONE` Add retry handling
- [x] `DONE` Add timeout handling
- [x] `DONE` Add structured-output helper
- [x] `DONE` Add Pydantic schemas for LLM responses
- [x] `DONE` Add basic LLM integration test

---

# PHASE 1 — MVP: Knowledge Model

## 1.1 Course Model

- [x] `DONE` Create `Course` entity
- [x] `DONE` Create `Topic` entity
- [x] `DONE` Create `Concept` entity
- [x] `DONE` Create `ConceptDependency` entity
- [x] `DONE` Add course/topic/concept repositories
- [x] `DONE` Add validation for concept dependencies
- [x] `DONE` Prevent invalid dependency cycles where appropriate

## 1.2 Initial Python Course

Create a small deterministic seed course for development.

- [x] `DONE` Create Python Fundamentals course definition
- [x] `DONE` Add approximately 10–15 concepts
- [x] `DONE` Add topic hierarchy
- [x] `DONE` Add prerequisite relationships
- [x] `DONE` Add descriptions for every concept
- [x] `DONE` Add concept difficulty estimates

Suggested initial concepts:

```text
Variables
Data Types
Conditionals
Loops
Functions
Arguments
Return Values
Classes
Objects
Inheritance
Polymorphism
Exceptions
```

## 1.3 Course Ingestion

- [x] `DONE` Define YAML/JSON course format
- [x] `DONE` Implement course ingestion script
- [x] `DONE` Validate course schema
- [x] `DONE` Insert course into database
- [x] `DONE` Insert topics
- [x] `DONE` Insert concepts
- [x] `DONE` Insert dependencies
- [x] `DONE` Add ingestion tests

Target command:

```bash
python scripts/ingest_course.py python.yaml
```

---

# PHASE 2 — MVP: Learner State

## 2.1 User

- [x] `DONE` Create `User` entity
- [x] `DONE` Implement basic user creation
- [x] `DONE` Implement user lookup
- [x] `DONE` Add CLI user selection/creation

## 2.2 User Concept State

Create `UserConceptState`.

Required fields:

```text
user_id
concept_id
mastery
confidence
attempt_count
correct_count
last_assessed_at
last_learned_at
status
```

- [x] `DONE` Create `UserConceptState`
- [x] `DONE` Add repository methods
- [x] `DONE` Initialize unknown concepts with neutral state
- [x] `DONE` Add serialization helpers
- [x] `DONE` Add learner-state retrieval

## 2.3 Initial Mastery Algorithm

Start deterministic. Do NOT implement advanced forgetting models yet.

- [x] `DONE` Implement basic evidence calculation
- [x] `DONE` Implement mastery update
- [x] `DONE` Implement confidence update
- [x] `DONE` Implement correct/incorrect counters
- [x] `DONE` Add unit tests for mastery updates
- [x] `DONE` Document mastery formula

Baseline example:

```text
new_mastery =
    0.7 * previous_mastery +
    0.3 * current_evidence
```

The exact constants may be changed during implementation, but the formula must remain deterministic and configurable.

---

# PHASE 3 — MVP: Event / Evidence System

## 3.1 Learning Events

Create `LearningEvent`.

- [x] `DONE` Create event entity
- [x] `DONE` Add event type enum
- [x] `DONE` Store timestamp
- [x] `DONE` Store user
- [x] `DONE` Store related concepts
- [x] `DONE` Store question/assessment references where applicable
- [x] `DONE` Store event metadata

Initial event types:

```text
course_started
topic_started
concept_learned
question_presented
question_answered
answer_correct
answer_incorrect
hint_requested
explanation_requested
assessment_started
assessment_completed
```

## 3.2 Event Service

- [x] `DONE` Implement event creation service
- [x] `DONE` Ensure meaningful user actions create events
- [x] `DONE` Add event retrieval
- [x] `DONE` Add event tests
- [x] `DONE` Ensure learner state changes can be traced back to events

---

# PHASE 4 — MVP: Question Bank

## 4.1 Question Model

Create:

```text
Question
QuestionConcept
```

Question fields:

```text
id
question
type
difficulty
answer
explanation
```

- [x] `DONE` Create `Question`
- [x] `DONE` Create `QuestionConcept`
- [x] `DONE` Add question repository
- [x] `DONE` Add question validation

Initial question types:

```text
mcq
true_false
short_answer
```

## 4.2 Question Generation

- [x] `DONE` Create question-generation prompt
- [x] `DONE` Create Pydantic question schema
- [x] `DONE` Generate questions with Groq
- [x] `DONE` Validate LLM output
- [x] `DONE` Reject malformed questions
- [x] `DONE` Persist valid questions
- [x] `DONE` Ensure every generated question maps to one or more concepts
- [x] `DONE` Add generated-question tests

## 4.3 Development Question Dataset

- [x] `DONE` Generate approximately 3 questions per concept initially
- [x] `DONE` Ensure variation in question wording
- [x] `DONE` Ensure difficulty labels vary
- [x] `DONE` Manually inspect initial dataset
- [x] `DONE` Fix generation prompts based on failures

---

# PHASE 5 — MVP: Assessment Engine

## 5.1 Assessment Model

Create:

```text
Assessment
AssessmentAttempt
QuestionAttempt
```

- [x] `DONE` Create assessment entities
- [x] `DONE` Record selected questions
- [x] `DONE` Record user answers
- [x] `DONE` Record correctness
- [x] `DONE` Record response time
- [x] `DONE` Record confidence where applicable
- [x] `DONE` Link attempts to concepts

## 5.2 Deterministic Question Selection

- [x] `DONE` Select questions by concept
- [x] `DONE` Select questions by difficulty
- [x] `DONE` Avoid immediate duplicate questions
- [x] `DONE` Prefer concepts with insufficient evidence
- [x] `DONE` Prefer concepts selected for current session
- [x] `DONE` Add question-selection tests

## 5.3 Assessment Evaluation

- [x] `DONE` Evaluate MCQ deterministically
- [x] `DONE` Evaluate true/false deterministically
- [x] `DONE` Implement short-answer evaluation using LLM
- [x] `DONE` Normalize evaluation output
- [x] `DONE` Separate correctness from explanation generation
- [x] `DONE` Update mastery from assessment evidence

---

# PHASE 6 — MVP: LangGraph Learning Workflow

## 6.1 Main Graph

Create first LangGraph workflow:

```text
START
  ↓
Load Learner State
  ↓
Select Concept
  ↓
Teach
  ↓
Assess
  ↓
Update Learner State
  ↓
Continue / Finish
```

- [x] `DONE` Define LangGraph state schema
- [x] `DONE` Implement `load_learner_state` node
- [x] `DONE` Implement `select_concept` node
- [x] `DONE` Implement `teach` node
- [x] `DONE` Implement `assess` node
- [x] `DONE` Implement `update_learner_state` node
- [x] `DONE` Implement terminal/continue routing
- [x] `DONE` Add graph-level tests

## 6.2 Node Responsibility Rules

- [x] `DONE` Keep learner-state calculations deterministic
- [x] `DONE` Keep concept selection deterministic
- [x] `DONE` Use LLM for teaching/content generation
- [x] `DONE` Use LLM for free-form answer interpretation where necessary
- [x] `DONE` Do not let the LLM directly overwrite mastery values
- [x] `DONE` Ensure all important decisions are explainable

---

# PHASE 7 — MVP: Terminal Experience

The terminal is the primary development interface. No frontend is required.

## 7.1 CLI

- [x] `DONE` Implement CLI entrypoint
- [x] `DONE` User creation/selection
- [x] `DONE` Course selection
- [x] `DONE` Display current learner state
- [x] `DONE` Start learning session
- [x] `DONE` Display generated lesson
- [x] `DONE` Present questions
- [x] `DONE` Collect answers
- [x] `DONE` Display assessment result
- [x] `DONE` Display updated mastery
- [x] `DONE` Explain why next concept was selected

Target:

```bash
python -m app.cli
```

Example experience:

```text
Adaptive Learning Platform

User: Divyanshu
Course: Python Fundamentals

Current Knowledge

Functions       82%
Classes         63%
Inheritance     41%

Today's objective:
Inheritance

Reason:
- Low mastery
- Important prerequisite relationship
- Recent assessment weakness
```

---

# PHASE 8 — MVP: Returning Learner / Diagnostic

This is a required MVP feature.

## 8.1 Return Detection

- [x] `DONE` Detect previous learning sessions
- [x] `DONE` Detect last activity
- [x] `DONE` Identify concepts not recently assessed
- [x] `DONE` Identify weak concepts

## 8.2 Diagnostic Assessment

- [x] `DONE` Select a small diagnostic set
- [x] `DONE` Keep diagnostic short
- [x] `DONE` Cover high-priority concepts
- [x] `DONE` Evaluate diagnostic
- [x] `DONE` Update learner state
- [x] `DONE` Resume learning from updated state

Expected flow:

```text
User returns
    ↓
Load learner state
    ↓
Select diagnostic concepts
    ↓
Ask 3–5 questions
    ↓
Evaluate
    ↓
Update knowledge state
    ↓
Select next lesson
```

---

# PHASE 9 — MVP: Explainability & Observability

## 9.1 Recommendation Reasons

Every concept recommendation must produce structured reasons.

Example:

```json
{
  "concept": "inheritance",
  "score": 0.82,
  "reasons": [
    "mastery=0.41",
    "prerequisite importance=high",
    "recent assessment weakness=true"
  ]
}
```

- [x] `DONE` Define recommendation explanation schema
- [x] `DONE` Store recommendation reasons
- [x] `DONE` Display reasons in CLI
- [x] `DONE` Add tests

## 9.2 LangSmith

- [x] `DONE` Enable LangSmith tracing
- [x] `DONE` Trace LangGraph runs
- [x] `DONE` Trace LLM calls
- [x] `DONE` Capture latency
- [x] `DONE` Capture failures
- [x] `DONE` Verify trace visibility

---

# MVP COMPLETION GATE

Do not start V1 until all of the following work:

- [x] `DONE` New learner can start a course
- [x] `DONE` Course has a concept graph
- [x] `DONE` Questions map to concepts
- [x] `DONE` Learning generates events
- [x] `DONE` Assessment updates learner state
- [x] `DONE` Learner state persists in PostgreSQL
- [x] `DONE` LangGraph orchestrates the learning loop
- [x] `DONE` CLI supports end-to-end learning
- [x] `DONE` Returning learner receives a diagnostic
- [x] `DONE` System resumes from updated knowledge state
- [x] `DONE` Recommendation reasons are visible
- [x] `DONE` Tests cover core deterministic logic

---

# V1 — Adaptive Learning

Goal:

> Move from "learning with memory" to a genuinely adaptive curriculum.

---

# V1.1 — Improved Mastery Model

- [x] `DONE` Add configurable evidence weighting
- [x] `DONE` Incorporate question difficulty
- [x] `DONE` Incorporate response correctness
- [x] `DONE` Incorporate recency
- [x] `DONE` Incorporate response time
- [x] `DONE` Incorporate confidence
- [x] `DONE` Add mastery update versioning
- [x] `DONE` Add regression tests for mastery behavior

---

# V1.2 — Confidence Model

- [x] `DONE` Ask confidence after selected questions
- [x] `DONE` Persist confidence
- [x] `DONE` Calculate confidence vs actual performance
- [x] `DONE` Detect overconfidence
- [x] `DONE` Detect underconfidence
- [x] `DONE` Add calibration metrics
- [x] `DONE` Use calibration when selecting activities

---

# V1.3 — Adaptive Difficulty

- [x] `DONE` Normalize difficulty to 0–1
- [x] `DONE` Create difficulty bands
- [x] `DONE` Select questions close to learner ability
- [x] `DONE` Increase difficulty after strong performance
- [x] `DONE` Decrease difficulty after weak performance
- [x] `DONE` Prevent oscillation from noisy answers
- [x] `DONE` Add adaptive difficulty tests

---

# V1.4 — Prerequisite-Aware Curriculum

- [x] `DONE` Implement prerequisite traversal
- [x] `DONE` Detect prerequisite weakness
- [x] `DONE` Prevent progression when prerequisites are critically weak
- [x] `DONE` Allow override for strong evidence
- [x] `DONE` Add prerequisite selection scoring
- [x] `DONE` Add tests for prerequisite scenarios

---

# V1.5 — LangGraph Subgraphs

Create specialized workflows:

```text
LearningGraph
DiagnosticGraph
TeachingGraph
AssessmentGraph
ReviewGraph
```

- [x] `DONE` Extract diagnostic workflow into subgraph
- [x] `DONE` Extract teaching workflow into subgraph
- [x] `DONE` Extract assessment workflow into subgraph
- [x] `DONE` Extract review workflow into subgraph
- [x] `DONE` Create orchestrator graph
- [x] `DONE` Define clear input/output contracts for each subgraph

---

# V1.6 — Misconception Detection

- [x] `DONE` Create `UserMisconception`
- [x] `DONE` Design misconception taxonomy
- [x] `DONE` Extract misconceptions from incorrect answers
- [x] `DONE` Store misconception confidence
- [x] `DONE` Count repeated misconceptions
- [x] `DONE` Track misconception resolution
- [x] `DONE` Generate targeted remediation
- [x] `DONE` Add misconception evaluation tests

---

# V1.7 — Learning Objectives

Represent learning at multiple levels:

```text
Understand
Recall
Apply
Analyze
Create
```

- [x] `DONE` Add objective model
- [x] `DONE` Map questions to objectives
- [x] `DONE` Track objective mastery
- [x] `DONE` Detect theory-vs-application gaps
- [x] `DONE` Use objective gaps in curriculum selection

---

# V1.8 — Adaptive Teaching Strategy

- [x] `DONE` Define teaching strategies
- [x] `DONE` Add explanation
- [x] `DONE` Add worked example
- [x] `DONE` Add analogy
- [x] `DONE` Add Socratic questioning
- [x] `DONE` Add practice-first teaching
- [x] `DONE` Choose strategy from learner state
- [x] `DONE` Add teaching-strategy evaluation

---

# V1.9 — Evaluation Framework

Create offline deterministic scenarios.

- [x] `DONE` Create synthetic learner scenarios
- [x] `DONE` Create expected concept-selection labels
- [x] `DONE` Create expected difficulty labels
- [x] `DONE` Create prerequisite scenarios
- [x] `DONE` Create misconception scenarios
- [x] `DONE` Implement automated evaluation runner
- [x] `DONE` Measure next-concept accuracy
- [x] `DONE` Measure prerequisite violation rate
- [x] `DONE` Measure mastery update consistency
- [x] `DONE` Measure assessment consistency

---

# V2 — Rich Learner Model

Goal:

> Represent what the learner knows, how confidently they know it, what they misunderstand, and how they can apply it.

---

# V2.1 — Rich Concept State

Extend `UserConceptState` to include:

```text
overall_mastery
recall_mastery
application_mastery
analysis_mastery
confidence
stability
difficulty_estimate
misconception_count
```

- [ ] `PENDING` Add rich concept-state fields
- [ ] `PENDING` Migrate existing data
- [ ] `PENDING` Update learner-state service
- [ ] `PENDING` Update curriculum engine

---

# V2.2 — Evidence Weighting

Define evidence levels:

```text
lesson_viewed      = low
MCQ                = medium
short_answer       = high
coding_exercise    = very_high
project            = very_high
```

- [ ] `PENDING` Create evidence-weight configuration
- [ ] `PENDING` Apply weights to mastery updates
- [ ] `PENDING` Add evidence-quality metadata
- [ ] `PENDING` Test different evidence sources

---

# V2.3 — Personalized Teaching Context

The teaching agent should receive:

```text
concept
mastery
recall ability
application ability
confidence
misconceptions
previous attempts
preferred strategy
```

- [ ] `PENDING` Build learner teaching context
- [ ] `PENDING` Add structured prompt
- [ ] `PENDING` Generate personalized explanations
- [ ] `PENDING` Generate targeted examples
- [ ] `PENDING` Generate misconception-specific remediation
- [ ] `PENDING` Test personalization quality

---

# V2.4 — Multiple Activity Types

Add:

```text
explanation
example
flashcard
MCQ
short answer
coding exercise
scenario
case study
mini project
```

- [ ] `PENDING` Create `LearningActivity` abstraction
- [ ] `PENDING` Implement activity selector
- [ ] `PENDING` Map activities to learning objectives
- [ ] `PENDING` Add activity effectiveness tracking

---

# V2.5 — User Goals

Create:

```text
Goal
    target_skill
    target_date
    available_time
    priority
```

- [ ] `PENDING` Add goal entity
- [ ] `PENDING` Add goal creation
- [ ] `PENDING` Add goal update
- [ ] `PENDING` Add goal-aware curriculum selection
- [ ] `PENDING` Add deadline-aware prioritization

---

# V2.6 — Cross-Course Knowledge Graph

- [ ] `PENDING` Separate global concepts from course-specific content
- [ ] `PENDING` Support concept reuse across courses
- [ ] `PENDING` Support cross-course prerequisites
- [ ] `PENDING` Build global learner knowledge graph
- [ ] `PENDING` Add cross-course recommendations

---

# V2.7 — LangGraph Production Persistence

- [ ] `PENDING` Add PostgreSQL-backed LangGraph checkpointer
- [ ] `PENDING` Define thread/session IDs
- [ ] `PENDING` Implement session resumption
- [ ] `PENDING` Verify checkpoint recovery
- [ ] `PENDING` Keep workflow state separate from learner database state
- [ ] `PENDING` Add recovery tests

---

# V3 — Product-Grade Learning Engine

Goal:

> Optimize learning outcomes, time, reliability, and measurable retention.

---

# V3.1 — Learning Session Planner

- [ ] `PENDING` Create `LearningSession`
- [ ] `PENDING` Create session objectives
- [ ] `PENDING` Estimate activity duration
- [ ] `PENDING` Plan session sequence
- [ ] `PENDING` Persist session plan
- [ ] `PENDING` Resume incomplete session

---

# V3.2 — Learning Budget

Users can specify:

```text
10 minutes
20 minutes
30 minutes
60 minutes
```

- [ ] `PENDING` Add session-duration input
- [ ] `PENDING` Estimate activity duration
- [ ] `PENDING` Score learning-value-per-minute
- [ ] `PENDING` Select highest-value activities
- [ ] `PENDING` Stop gracefully when budget is exhausted
- [ ] `PENDING` Test different budgets

Example selection score:

```text
priority =
    importance
    * weakness
    * prerequisite_impact
    / estimated_time
```

---

# V3.3 — Recommendation Explainability

- [ ] `PENDING` Create recommendation scoring schema
- [ ] `PENDING` Store individual factors
- [ ] `PENDING` Store final score
- [ ] `PENDING` Store recommendation explanation
- [ ] `PENDING` Display recommendation rationale in CLI
- [ ] `PENDING` Add explanation regression tests

---

# V3.4 — Coding Evaluation

- [ ] `PENDING` Create coding activity type
- [ ] `PENDING` Generate coding problems
- [ ] `PENDING` Create deterministic test cases
- [ ] `PENDING` Add isolated execution environment
- [ ] `PENDING` Execute submissions safely
- [ ] `PENDING` Capture execution results
- [ ] `PENDING` Use LLM for explanation only
- [ ] `PENDING` Map failures to concepts
- [ ] `PENDING` Update learner state from coding evidence

Important:

```text
LLM explanation
≠
source of truth for code correctness
```

---

# V3.5 — Synthetic Learners

Create simulated learner profiles:

```text
Learner A
High recall / low application

Learner B
High confidence / low mastery

Learner C
Strong prerequisites / weak advanced topics

Learner D
Long inactivity

Learner E
Rapid learner
```

- [ ] `PENDING` Create synthetic learner generator
- [ ] `PENDING` Generate learner histories
- [ ] `PENDING` Simulate assessment responses
- [ ] `PENDING` Run curriculum engine over synthetic learners
- [ ] `PENDING` Compare recommendations against expected behavior

---

# V3.6 — Learning Engine Evaluation

Measure:

```text
next-concept accuracy
diagnostic efficiency
mastery convergence
retention
time-to-mastery
prerequisite violations
assessment quality
```

- [ ] `PENDING` Create evaluation dataset
- [ ] `PENDING` Implement evaluation runner
- [ ] `PENDING` Add baseline strategy
- [ ] `PENDING` Compare adaptive strategies
- [ ] `PENDING` Track evaluation metrics over time
- [ ] `PENDING` Add CI evaluation checks

---

# V3.7 — A/B Learning Strategies

Compare:

```text
A: Sequential curriculum
B: Mastery-based curriculum
C: Mastery + adaptive assessment
D: Mastery + adaptive assessment + misconceptions
```

- [ ] `PENDING` Add strategy abstraction
- [ ] `PENDING` Implement baseline strategy
- [ ] `PENDING` Implement adaptive strategies
- [ ] `PENDING` Define outcome metrics
- [ ] `PENDING` Build experiment runner
- [ ] `PENDING` Compare strategies

---

# V3.8 — FastAPI API

Create endpoints:

```text
POST /api/users
GET  /api/users/{user_id}

POST /api/sessions
GET  /api/sessions/{session_id}

POST /api/assessment/start
POST /api/assessment/{attempt_id}/answer

GET  /api/learner/{user_id}/state
GET  /api/learner/{user_id}/progress

POST /api/learning/continue

GET /api/health
```

- [ ] `PENDING` Implement health endpoint
- [ ] `PENDING` Implement user endpoints
- [ ] `PENDING` Implement learner-state endpoint
- [ ] `PENDING` Implement session endpoints
- [ ] `PENDING` Implement assessment endpoints
- [ ] `PENDING` Implement learning continuation endpoint
- [ ] `PENDING` Add API tests
- [ ] `PENDING` Add request/response schemas

---

# V3.9 — Web Frontend

Build a modern, responsive web application for the learner dashboard and interactive learning loop.

Key UI views:

```text
/                  Course selection & learner profile
/learn/[course]    Interactive learning session (lesson, quiz, instant grading)
/dashboard         Knowledge DAG graph visualizer & concept mastery matrix
/diagnostic        Returning learner diagnostic calibration quiz
/studio            Course creator (PDF/URL/Prompt to curriculum)
```

- [ ] `PENDING` Initialize Next.js 14+ / TypeScript frontend with TailwindCSS / Vanilla CSS
- [ ] `PENDING` Build interactive Knowledge Graph visualizer (concept DAG nodes & prerequisite links)
- [ ] `PENDING` Build pedagogical Lesson reader with markdown & syntax highlighting
- [ ] `PENDING` Build Assessment Question quiz UI (MCQ, True/False, Short Answer)
- [ ] `PENDING` Build real-time mastery delta animations and progress bars
- [ ] `PENDING` Build Returning Learner diagnostic modal & calibration view
- [ ] `PENDING` Integrate with FastAPI backend endpoints via typed API client
- [ ] `PENDING` Add responsive layout & dark mode theme
- [ ] `PENDING` Add frontend component tests

---

# V3.10 — Full-Stack Vercel Deployment

- [ ] `PENDING` Create `api/index.py` for FastAPI serverless adapter
- [ ] `PENDING` Configure Next.js frontend build on Vercel
- [ ] `PENDING` Configure environment variables on Vercel (`GROQ_API_KEY`, `DATABASE_URL`, `LANGCHAIN_*`)
- [ ] `PENDING` Configure production PostgreSQL database
- [ ] `PENDING` Deploy staging environment
- [ ] `PENDING` Run API and frontend smoke tests
- [ ] `PENDING` Deploy production
- [ ] `PENDING` Verify Groq connectivity in production
- [ ] `PENDING` Verify PostgreSQL connectivity in production
- [ ] `PENDING` Verify LangGraph persistence in production

---

# POST-V3 — ADVANCED LEARNING RESEARCH

These are intentionally deferred until after V3.

The baseline learner model and evaluation framework must exist before experimenting with these approaches.

---

# Advanced 0 — Dynamic Curriculum & Question Synthesizer

Synthesize full course curricula, prerequisite DAGs, and question banks directly from external sources (PDFs, documentation URLs, Markdown, and custom prompts) into validated YAML files and database entries.

Pipeline:

```text
PDF / URL / Prompt
    ↓
Text extraction & chunking
    ↓
LLM curriculum DAG synthesis
    ↓
DAG cycle validation
    ↓
Question bank auto-generation
    ↓
YAML export & database ingestion
```

- [ ] `PENDING` Add document text extractor for PDFs (`pypdf` / `pdfplumber`)
- [ ] `PENDING` Add URL content scraper and markdown extractor
- [ ] `PENDING` Support raw text, markdown documents, and syllabus outlines
- [ ] `PENDING` Handle chunking, preprocessing, and token budgeting for large source documents
- [ ] `PENDING` Define structured LLM extraction schema for courses, topics, and concepts
- [ ] `PENDING` Infer prerequisite relationships and dependency directions from source content
- [ ] `PENDING` Enforce DAG cycle validation with `validate_dag()`
- [ ] `PENDING` Auto-resolve or prune cyclic dependencies
- [ ] `PENDING` Assign initial normalized difficulty estimates
- [ ] `PENDING` Generate comprehensive question bank across concepts (MCQ, True/False, Short Answer)
- [ ] `PENDING` Distribute questions across difficulty tiers (easy, medium, hard)
- [ ] `PENDING` Validate question options, unambiguous single correct answers, and explanations
- [ ] `PENDING` Deduplicate and filter low-quality questions
- [ ] `PENDING` Export clean, version-controlled YAML files to `data/courses/{slug}.yaml`
- [ ] `PENDING` Export corresponding question bank YAML to `data/questions/{slug}_questions.yaml`
- [ ] `PENDING` Provide transactional database ingestion pipeline
- [ ] `PENDING` Add CLI command `python -m app.cli create-course --pdf <path> --url <url> --prompt <topic>`
- [ ] `PENDING` Add unit and integration tests for document extraction, DAG synthesis, and YAML roundtrip

---

# Advanced 1 — Forgetting / Retention Model

Do NOT implement in MVP/V1/V2/V3.

- [ ] `PENDING` Create experimental branch
- [ ] `PENDING` Define retention/stability state
- [ ] `PENDING` Research spaced-repetition methods
- [ ] `PENDING` Implement baseline review scheduler
- [ ] `PENDING` Evaluate retention prediction
- [ ] `PENDING` Compare against V3 baseline

Candidate approaches:

```text
SM-2
FSRS
custom retention model
```

---

# Advanced 2 — Bayesian Knowledge Tracing

- [ ] `PENDING` Define hidden knowledge state
- [ ] `PENDING` Define observable responses
- [ ] `PENDING` Implement BKT baseline
- [ ] `PENDING` Tune transition/guess/slip parameters
- [ ] `PENDING` Compare BKT against deterministic mastery
- [ ] `PENDING` Evaluate predictive accuracy

---

# Advanced 3 — Item Response Theory

- [ ] `PENDING` Model learner ability
- [ ] `PENDING` Model item difficulty
- [ ] `PENDING` Model item discrimination
- [ ] `PENDING` Implement IRT baseline
- [ ] `PENDING` Implement adaptive assessment selection
- [ ] `PENDING` Compare against V3 question selection

---

# Advanced 4 — Deep Knowledge Tracing

Only after enough interaction data exists.

- [ ] `PENDING` Define learner-response sequence dataset
- [ ] `PENDING` Build training pipeline
- [ ] `PENDING` Create learner sequence model
- [ ] `PENDING` Predict future correctness
- [ ] `PENDING` Compare against BKT
- [ ] `PENDING` Compare against deterministic baseline

---

# Advanced 5 — Hybrid Knowledge Tracing + IRT

- [ ] `PENDING` Combine learner state with item model
- [ ] `PENDING` Implement information-gain question selection
- [ ] `PENDING` Evaluate diagnostic efficiency
- [ ] `PENDING` Evaluate number of questions needed to reach confidence threshold

---

# Advanced 6 — Reinforcement Learning for Curriculum Selection

Only after V3 evaluation infrastructure is stable.

State:

```text
learner knowledge state
confidence
goals
time budget
recent history
```

Actions:

```text
teach
review
assess
increase difficulty
decrease difficulty
practice
project
```

Reward:

```text
knowledge gain
retention
goal progress
time efficiency
```

Tasks:

- [ ] `PENDING` Define state representation
- [ ] `PENDING` Define action space
- [ ] `PENDING` Define reward
- [ ] `PENDING` Build simulation environment
- [ ] `PENDING` Train offline
- [ ] `PENDING` Compare against V3 policy
- [ ] `PENDING` Only consider online experimentation after offline validation

---

# Advanced 7 — Personalized Pedagogy

Learn not just WHAT to teach, but HOW to teach it.

Candidate strategies:

```text
example-first
explanation-first
Socratic
practice-first
analogy-first
visual-first
```

- [ ] `PENDING` Track effectiveness by learner
- [ ] `PENDING` Build teaching-strategy performance metrics
- [ ] `PENDING` Personalize strategy selection
- [ ] `PENDING` Compare personalized vs global strategy

---

# Advanced 8 — Global Learner Representation

Build a persistent learner profile:

```text
Knowledge
Skills
Misconceptions
Confidence calibration
Historical performance
Learning preferences
Goals
Behavioral patterns
```

- [ ] `PENDING` Design global learner schema
- [ ] `PENDING` Merge cross-course evidence
- [ ] `PENDING` Support skill transfer
- [ ] `PENDING` Support career/goal-oriented curriculum generation

---

# Engineering Rules

These rules apply throughout the project.

## Rule 1 — LLM Is Not the Learner Model

- [ ] `PENDING` Keep mastery deterministic or statistically modeled
- [ ] `PENDING` Keep LLM output advisory
- [ ] `PENDING` Validate structured LLM output
- [ ] `PENDING` Never blindly persist arbitrary LLM state

## Rule 2 — LangGraph Is Workflow Orchestration

- [ ] `PENDING` Use LangGraph for workflows
- [ ] `PENDING` Keep domain logic in services
- [ ] `PENDING` Keep database logic in repositories
- [ ] `PENDING` Keep prompts separate from graph logic

## Rule 3 — PostgreSQL Is Long-Term Source of Truth

- [ ] `PENDING` Persist learner state in PostgreSQL
- [ ] `PENDING` Persist learning events
- [ ] `PENDING` Persist assessments
- [ ] `PENDING` Persist misconceptions
- [ ] `PENDING` Keep durable learner state independent from transient graph state

## Rule 4 — Explain Every Learning Decision

For every selected concept/activity, be able to answer:

```text
Why was this selected?
What evidence caused this decision?
What was the learner state?
What alternatives were considered?
```

## Rule 5 — Deterministic First

Before adding advanced ML:

- [ ] `PENDING` Create deterministic baseline
- [ ] `PENDING` Measure baseline performance
- [ ] `PENDING` Compare every advanced method against baseline

---

# Definition of Done

A feature is `DONE` only when:

- [ ] Implementation exists
- [ ] Unit tests exist where applicable
- [ ] Integration tests exist where applicable
- [ ] Data model changes are migrated
- [ ] Errors are handled
- [ ] Logging/tracing exists for important paths
- [ ] Documentation is updated
- [ ] CLI/API behavior is manually verified
- [ ] No secrets are hard-coded

---

# Coding Agent Instructions

The coding agent should follow these rules:

1. Work on the earliest `PENDING` task whose dependencies are satisfied.
2. Change its status to `IN_PROGRESS` before implementation.
3. Change it to `DONE` only after tests and verification pass.
4. Do not skip ahead to later phases unless explicitly instructed.
5. Do not introduce advanced methods before the defined phase.
6. Preserve deterministic learner-model logic separately from LLM behavior.
7. Prefer small, testable modules over large agent files.
8. Add tests with every meaningful feature.
9. Keep database migrations versioned.
10. Build the web frontend in V3.9 as specified in the roadmap.
11. Use the terminal CLI as the primary MVP interface.
12. Use Groq with `openai/gpt-oss-120b` through configuration.
13. Use LangGraph for orchestration.
14. Target Vercel compatibility for the API layer.
15. Do not introduce a vector database unless a later requirement explicitly justifies it.

---

# Current Project Status

Set these manually as work progresses.

```yaml
phase: "V1 COMPLETE (Adaptive Learning Complete)"
overall_status: "READY_FOR_V2"
current_task: "V2.1 — Rich Concept State (overall_mastery, recall_mastery, application_mastery, analysis_mastery, stability, misconception_count)"
blocked_tasks: []
last_completed_task: "V1.9 — Evaluation Framework (V1 ADAPTIVE LEARNING MILESTONE COMPLETE)"
```
