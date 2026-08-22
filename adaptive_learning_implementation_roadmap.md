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

- [ ] `PENDING` Create `User` entity
- [ ] `PENDING` Implement basic user creation
- [ ] `PENDING` Implement user lookup
- [ ] `PENDING` Add CLI user selection/creation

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

- [ ] `PENDING` Create `UserConceptState`
- [ ] `PENDING` Add repository methods
- [ ] `PENDING` Initialize unknown concepts with neutral state
- [ ] `PENDING` Add serialization helpers
- [ ] `PENDING` Add learner-state retrieval

## 2.3 Initial Mastery Algorithm

Start deterministic. Do NOT implement advanced forgetting models yet.

- [ ] `PENDING` Implement basic evidence calculation
- [ ] `PENDING` Implement mastery update
- [ ] `PENDING` Implement confidence update
- [ ] `PENDING` Implement correct/incorrect counters
- [ ] `PENDING` Add unit tests for mastery updates
- [ ] `PENDING` Document mastery formula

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

- [ ] `PENDING` Create event entity
- [ ] `PENDING` Add event type enum
- [ ] `PENDING` Store timestamp
- [ ] `PENDING` Store user
- [ ] `PENDING` Store related concepts
- [ ] `PENDING` Store question/assessment references where applicable
- [ ] `PENDING` Store event metadata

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

- [ ] `PENDING` Implement event creation service
- [ ] `PENDING` Ensure meaningful user actions create events
- [ ] `PENDING` Add event retrieval
- [ ] `PENDING` Add event tests
- [ ] `PENDING` Ensure learner state changes can be traced back to events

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

- [ ] `PENDING` Create `Question`
- [ ] `PENDING` Create `QuestionConcept`
- [ ] `PENDING` Add question repository
- [ ] `PENDING` Add question validation

Initial question types:

```text
mcq
true_false
short_answer
```

## 4.2 Question Generation

- [ ] `PENDING` Create question-generation prompt
- [ ] `PENDING` Create Pydantic question schema
- [ ] `PENDING` Generate questions with Groq
- [ ] `PENDING` Validate LLM output
- [ ] `PENDING` Reject malformed questions
- [ ] `PENDING` Persist valid questions
- [ ] `PENDING` Ensure every generated question maps to one or more concepts
- [ ] `PENDING` Add generated-question tests

## 4.3 Development Question Dataset

- [ ] `PENDING` Generate approximately 3 questions per concept initially
- [ ] `PENDING` Ensure variation in question wording
- [ ] `PENDING` Ensure difficulty labels vary
- [ ] `PENDING` Manually inspect initial dataset
- [ ] `PENDING` Fix generation prompts based on failures

---

# PHASE 5 — MVP: Assessment Engine

## 5.1 Assessment Model

Create:

```text
Assessment
AssessmentAttempt
QuestionAttempt
```

- [ ] `PENDING` Create assessment entities
- [ ] `PENDING` Record selected questions
- [ ] `PENDING` Record user answers
- [ ] `PENDING` Record correctness
- [ ] `PENDING` Record response time
- [ ] `PENDING` Record confidence where applicable
- [ ] `PENDING` Link attempts to concepts

## 5.2 Deterministic Question Selection

- [ ] `PENDING` Select questions by concept
- [ ] `PENDING` Select questions by difficulty
- [ ] `PENDING` Avoid immediate duplicate questions
- [ ] `PENDING` Prefer concepts with insufficient evidence
- [ ] `PENDING` Prefer concepts selected for current session
- [ ] `PENDING` Add question-selection tests

## 5.3 Assessment Evaluation

- [ ] `PENDING` Evaluate MCQ deterministically
- [ ] `PENDING` Evaluate true/false deterministically
- [ ] `PENDING` Implement short-answer evaluation using LLM
- [ ] `PENDING` Normalize evaluation output
- [ ] `PENDING` Separate correctness from explanation generation
- [ ] `PENDING` Update mastery from assessment evidence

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

- [ ] `PENDING` Define LangGraph state schema
- [ ] `PENDING` Implement `load_learner_state` node
- [ ] `PENDING` Implement `select_concept` node
- [ ] `PENDING` Implement `teach` node
- [ ] `PENDING` Implement `assess` node
- [ ] `PENDING` Implement `update_learner_state` node
- [ ] `PENDING` Implement terminal/continue routing
- [ ] `PENDING` Add graph-level tests

## 6.2 Node Responsibility Rules

- [ ] `PENDING` Keep learner-state calculations deterministic
- [ ] `PENDING` Keep concept selection deterministic
- [ ] `PENDING` Use LLM for teaching/content generation
- [ ] `PENDING` Use LLM for free-form answer interpretation where necessary
- [ ] `PENDING` Do not let the LLM directly overwrite mastery values
- [ ] `PENDING` Ensure all important decisions are explainable

---

# PHASE 7 — MVP: Terminal Experience

The terminal is the primary development interface. No frontend is required.

## 7.1 CLI

- [ ] `PENDING` Implement CLI entrypoint
- [ ] `PENDING` User creation/selection
- [ ] `PENDING` Course selection
- [ ] `PENDING` Display current learner state
- [ ] `PENDING` Start learning session
- [ ] `PENDING` Display generated lesson
- [ ] `PENDING` Present questions
- [ ] `PENDING` Collect answers
- [ ] `PENDING` Display assessment result
- [ ] `PENDING` Display updated mastery
- [ ] `PENDING` Explain why next concept was selected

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

- [ ] `PENDING` Detect previous learning sessions
- [ ] `PENDING` Detect last activity
- [ ] `PENDING` Identify concepts not recently assessed
- [ ] `PENDING` Identify weak concepts

## 8.2 Diagnostic Assessment

- [ ] `PENDING` Select a small diagnostic set
- [ ] `PENDING` Keep diagnostic short
- [ ] `PENDING` Cover high-priority concepts
- [ ] `PENDING` Evaluate diagnostic
- [ ] `PENDING` Update learner state
- [ ] `PENDING` Resume learning from updated state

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

- [ ] `PENDING` Define recommendation explanation schema
- [ ] `PENDING` Store recommendation reasons
- [ ] `PENDING` Display reasons in CLI
- [ ] `PENDING` Add tests

## 9.2 LangSmith

- [ ] `PENDING` Enable LangSmith tracing
- [ ] `PENDING` Trace LangGraph runs
- [ ] `PENDING` Trace LLM calls
- [ ] `PENDING` Capture latency
- [ ] `PENDING` Capture failures
- [ ] `PENDING` Verify trace visibility

---

# MVP COMPLETION GATE

Do not start V1 until all of the following work:

- [ ] `PENDING` New learner can start a course
- [ ] `PENDING` Course has a concept graph
- [ ] `PENDING` Questions map to concepts
- [ ] `PENDING` Learning generates events
- [ ] `PENDING` Assessment updates learner state
- [ ] `PENDING` Learner state persists in PostgreSQL
- [ ] `PENDING` LangGraph orchestrates the learning loop
- [ ] `PENDING` CLI supports end-to-end learning
- [ ] `PENDING` Returning learner receives a diagnostic
- [ ] `PENDING` System resumes from updated knowledge state
- [ ] `PENDING` Recommendation reasons are visible
- [ ] `PENDING` Tests cover core deterministic logic

---

# V1 — Adaptive Learning

Goal:

> Move from "learning with memory" to a genuinely adaptive curriculum.

---

# V1.1 — Improved Mastery Model

- [ ] `PENDING` Add configurable evidence weighting
- [ ] `PENDING` Incorporate question difficulty
- [ ] `PENDING` Incorporate response correctness
- [ ] `PENDING` Incorporate recency
- [ ] `PENDING` Incorporate response time
- [ ] `PENDING` Incorporate confidence
- [ ] `PENDING` Add mastery update versioning
- [ ] `PENDING` Add regression tests for mastery behavior

---

# V1.2 — Confidence Model

- [ ] `PENDING` Ask confidence after selected questions
- [ ] `PENDING` Persist confidence
- [ ] `PENDING` Calculate confidence vs actual performance
- [ ] `PENDING` Detect overconfidence
- [ ] `PENDING` Detect underconfidence
- [ ] `PENDING` Add calibration metrics
- [ ] `PENDING` Use calibration when selecting activities

---

# V1.3 — Adaptive Difficulty

- [ ] `PENDING` Normalize difficulty to 0–1
- [ ] `PENDING` Create difficulty bands
- [ ] `PENDING` Select questions close to learner ability
- [ ] `PENDING` Increase difficulty after strong performance
- [ ] `PENDING` Decrease difficulty after weak performance
- [ ] `PENDING` Prevent oscillation from noisy answers
- [ ] `PENDING` Add adaptive difficulty tests

---

# V1.4 — Prerequisite-Aware Curriculum

- [ ] `PENDING` Implement prerequisite traversal
- [ ] `PENDING` Detect prerequisite weakness
- [ ] `PENDING` Prevent progression when prerequisites are critically weak
- [ ] `PENDING` Allow override for strong evidence
- [ ] `PENDING` Add prerequisite selection scoring
- [ ] `PENDING` Add tests for prerequisite scenarios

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

- [ ] `PENDING` Extract diagnostic workflow into subgraph
- [ ] `PENDING` Extract teaching workflow into subgraph
- [ ] `PENDING` Extract assessment workflow into subgraph
- [ ] `PENDING` Extract review workflow into subgraph
- [ ] `PENDING` Create orchestrator graph
- [ ] `PENDING` Define clear input/output contracts for each subgraph

---

# V1.6 — Misconception Detection

- [ ] `PENDING` Create `UserMisconception`
- [ ] `PENDING` Design misconception taxonomy
- [ ] `PENDING` Extract misconceptions from incorrect answers
- [ ] `PENDING` Store misconception confidence
- [ ] `PENDING` Count repeated misconceptions
- [ ] `PENDING` Track misconception resolution
- [ ] `PENDING` Generate targeted remediation
- [ ] `PENDING` Add misconception evaluation tests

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

- [ ] `PENDING` Add objective model
- [ ] `PENDING` Map questions to objectives
- [ ] `PENDING` Track objective mastery
- [ ] `PENDING` Detect theory-vs-application gaps
- [ ] `PENDING` Use objective gaps in curriculum selection

---

# V1.8 — Adaptive Teaching Strategy

- [ ] `PENDING` Define teaching strategies
- [ ] `PENDING` Add explanation
- [ ] `PENDING` Add worked example
- [ ] `PENDING` Add analogy
- [ ] `PENDING` Add Socratic questioning
- [ ] `PENDING` Add practice-first teaching
- [ ] `PENDING` Choose strategy from learner state
- [ ] `PENDING` Add teaching-strategy evaluation

---

# V1.9 — Evaluation Framework

Create offline deterministic scenarios.

- [ ] `PENDING` Create synthetic learner scenarios
- [ ] `PENDING` Create expected concept-selection labels
- [ ] `PENDING` Create expected difficulty labels
- [ ] `PENDING` Create prerequisite scenarios
- [ ] `PENDING` Create misconception scenarios
- [ ] `PENDING` Implement automated evaluation runner
- [ ] `PENDING` Measure next-concept accuracy
- [ ] `PENDING` Measure prerequisite violation rate
- [ ] `PENDING` Measure mastery update consistency
- [ ] `PENDING` Measure assessment consistency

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

# V3.9 — Vercel Deployment

- [ ] `PENDING` Create `api/index.py`
- [ ] `PENDING` Configure Vercel deployment
- [ ] `PENDING` Configure environment variables
- [ ] `PENDING` Configure production database
- [ ] `PENDING` Deploy staging environment
- [ ] `PENDING` Run API smoke tests
- [ ] `PENDING` Deploy production
- [ ] `PENDING` Verify Groq connectivity in production
- [ ] `PENDING` Verify PostgreSQL connectivity in production
- [ ] `PENDING` Verify LangGraph persistence in production

---

# POST-V3 — ADVANCED LEARNING RESEARCH

These are intentionally deferred until after V3.

The baseline learner model and evaluation framework must exist before experimenting with these approaches.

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
10. Do not add a frontend until explicitly requested.
11. Use the terminal CLI as the primary MVP interface.
12. Use Groq with `openai/gpt-oss-120b` through configuration.
13. Use LangGraph for orchestration.
14. Target Vercel compatibility for the API layer.
15. Do not introduce a vector database unless a later requirement explicitly justifies it.

---

# Current Project Status

Set these manually as work progresses.

```yaml
phase: "PHASE 2"
overall_status: "IN_PROGRESS"
current_task: "PHASE 2 — MVP: Learner State (2.1 User, 2.2 User Concept State, 2.3 Initial Mastery Algorithm)"
blocked_tasks: []
last_completed_task: "PHASE 1 — MVP: Knowledge Model"
```
