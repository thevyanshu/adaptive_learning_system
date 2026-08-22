# Adaptive Learning Platform — Code Correctness & Quality Review Specification

## Purpose

This document instructs the coding agent how to review the Adaptive Learning Platform implementation for correctness, maintainability, security, performance, tests, and accessibility.

The review must be performed after implementing a meaningful task, phase, or feature, and before marking that work as `DONE`.

The review must evaluate the implementation against the actual product requirements and the architecture defined in the implementation roadmap.

---

# Review Principles

The coding agent must:

1. Review the actual implementation, not just the intended behavior.
2. Compare implementation behavior against the problem statement and roadmap.
3. Identify both functional defects and architectural defects.
4. Prefer deterministic verification over assumptions.
5. Run relevant tests and tools whenever available.
6. Distinguish confirmed defects from potential risks.
7. Report concrete evidence for every finding.
8. Avoid marking code `DONE` when a High Importance criterion has an unresolved material defect.
9. Re-check affected tests after fixing issues.
10. Never weaken requirements merely to make tests pass.

---

# Severity Levels

Use these severity levels for findings:

## CRITICAL

The feature is unsafe, fundamentally incorrect, or unusable.

Examples:

- learner state can be corrupted
- unauthorized access to another user's learning data
- secrets exposed
- core learning loop does not work
- production deployment cannot execute the core API

## HIGH

The implementation materially violates requirements or creates a substantial engineering risk.

Examples:

- mastery is updated incorrectly
- prerequisite logic is wrong
- LangGraph state is incorrectly persisted
- important product requirement is missing
- major security vulnerability
- core feature has no meaningful test coverage

## MEDIUM

The feature works but has meaningful quality, maintainability, efficiency, or testing issues.

Examples:

- unnecessary repeated LLM calls
- poor error handling
- missing edge-case tests
- inefficient database queries
- duplicated business logic

## LOW

Minor improvement or polish.

Examples:

- naming issue
- small refactor
- minor logging improvement
- documentation gap

---

# 1. Problem Statement Alignment — HIGH IMPORTANCE

## Objective

Verify that the implementation actually solves the adaptive learning problem rather than merely implementing isolated features.

The core product behavior is:

```text
Learn
  ↓
Observe evidence
  ↓
Update learner knowledge
  ↓
Detect weaknesses / uncertainty
  ↓
Choose next learning activity
  ↓
Teach
  ↓
Assess
  ↓
Update learner knowledge
  ↓
Repeat
```

For returning users:

```text
User returns
  ↓
Load historical learner state
  ↓
Identify knowledge that needs verification
  ↓
Run diagnostic knowledge check
  ↓
Update learner state
  ↓
Resume appropriate learning path
```

## Required checks

- [ ] Verify the implementation addresses the actual requirement, not just the UI/API surface.
- [ ] Verify concepts are represented explicitly.
- [ ] Verify user learning state is persisted.
- [ ] Verify assessment evidence can update learner state.
- [ ] Verify learner state influences subsequent curriculum decisions.
- [ ] Verify the system can distinguish strong, weak, and insufficiently-evaluated knowledge.
- [ ] Verify returning users can receive a diagnostic check before continuing.
- [ ] Verify the diagnostic result can change the subsequent learning path.
- [ ] Verify prerequisite relationships influence curriculum decisions where implemented.
- [ ] Verify LLM output is not treated as the sole source of truth for learner mastery.
- [ ] Verify long-term learner state is separate from transient workflow state.
- [ ] Verify the implementation follows the current roadmap phase and does not accidentally depend on deferred advanced features.
- [ ] Verify advanced forgetting/BKT/IRT/DTM/RL approaches are not silently introduced before the post-V3 stage.

## Specific adaptive-learning checks

### Learner state

Confirm that:

```text
User
  →
Concept
  →
Evidence
  →
Learner State
```

is represented in the implementation.

The agent must identify:

- where learner state is stored
- how it is updated
- what inputs influence the update
- what code reads the state to make future decisions

### Evidence

Confirm that meaningful interactions create evidence/events.

Examples:

```text
question_answered
assessment_completed
concept_learned
coding_submission
confidence_submitted
```

Verify that evidence is not discarded after the LLM response.

### Curriculum decisions

For every recommendation, confirm that the system has a reproducible reason.

Example:

```text
selected concept = inheritance

reasons:
- mastery is low
- prerequisite relevance is high
- recent assessment performance is weak
```

### Returning user

Verify:

```text
historical state
→ diagnostic
→ state update
→ changed recommendation
```

is actually implemented.

## Alignment verdict

The agent must provide:

```text
ALIGNMENT: PASS / FAIL / PASS WITH WARNINGS
```

If the core adaptive learning loop is missing or materially incorrect, the result must be `FAIL`.

---

# 2. Code Quality — HIGH IMPORTANCE

## Objective

Verify that the implementation is maintainable, modular, readable, and consistent with the intended architecture.

## Architecture checks

- [ ] Business logic is separated from API handlers.
- [ ] Database access is separated from business logic.
- [ ] LLM integration is isolated behind a client/service layer.
- [ ] Prompts are not scattered throughout unrelated files.
- [ ] LangGraph orchestration is separated from domain logic.
- [ ] Learner-state calculation is not embedded directly inside graph nodes unnecessarily.
- [ ] Configuration is centralized.
- [ ] External integrations are abstracted where useful.
- [ ] No unnecessary global mutable state exists.
- [ ] Circular dependencies are avoided.

Recommended separation:

```text
API
 ↓
Application/service layer
 ↓
Domain logic
 ↓
Repository / persistence
```

and:

```text
LangGraph
 ↓
Service/domain functions
 ↓
Persistence
```

## Readability checks

- [ ] Names clearly communicate intent.
- [ ] Functions have focused responsibilities.
- [ ] Functions are not unnecessarily large.
- [ ] Classes are not overloaded with unrelated responsibilities.
- [ ] Complex algorithms have comments explaining why, not merely what.
- [ ] Type hints are used consistently.
- [ ] Pydantic schemas are used at system boundaries.
- [ ] Magic numbers are configurable constants.
- [ ] Duplicate business logic is avoided.
- [ ] Dead code is removed.
- [ ] Unused dependencies are removed.

## Python-specific checks

- [ ] Code follows modern Python typing practices.
- [ ] Async code is used consistently where required.
- [ ] Blocking operations are not accidentally executed in async request paths.
- [ ] Exceptions are handled intentionally.
- [ ] Broad `except Exception` blocks are avoided unless justified.
- [ ] Resource management uses context managers where appropriate.
- [ ] Mutable default arguments are avoided.
- [ ] Database sessions are safely managed.
- [ ] Input validation is performed at boundaries.

## LangGraph-specific checks

- [ ] Graph state has a clear schema.
- [ ] Nodes have focused responsibilities.
- [ ] Routing conditions are explicit.
- [ ] Graph loops have clear termination behavior.
- [ ] Transient graph state is not incorrectly treated as permanent learner state.
- [ ] Checkpoint/thread semantics are used consistently.
- [ ] Failures inside nodes are handled appropriately.
- [ ] Graph behavior is testable without invoking the entire application.

## LLM-specific checks

- [ ] Structured output is validated.
- [ ] LLM prompts are versionable and testable.
- [ ] LLM responses are not trusted blindly.
- [ ] Invalid structured responses are handled.
- [ ] Model configuration is externalized.
- [ ] Token-heavy prompts are not unnecessarily duplicated.

## Code quality verdict

```text
CODE QUALITY: PASS / FAIL / PASS WITH WARNINGS
```

---

# 3. Security — MEDIUM IMPORTANCE

## Objective

Verify that the implementation does not expose user data, secrets, database access, or unsafe execution capabilities.

Security is especially important because this application stores potentially detailed learner histories and may eventually execute user-generated code.

## Secrets

- [ ] No API keys are hard-coded.
- [ ] No database credentials are hard-coded.
- [ ] `.env` files are not committed.
- [ ] Production secrets are supplied through environment variables.
- [ ] Error messages do not expose secrets.
- [ ] Logs do not print API keys or credentials.
- [ ] Prompt payloads do not accidentally include secrets.

## Authentication / authorization

Where authentication exists:

- [ ] A user cannot access another user's learner state.
- [ ] A user cannot modify another user's assessment records.
- [ ] A user cannot access another user's LangGraph thread/session.
- [ ] Authorization is enforced server-side.
- [ ] User IDs are not treated as sufficient authentication by themselves.

For MVP CLI-only mode, document clearly if authentication is intentionally absent.

## Input validation

- [ ] User input is validated.
- [ ] API payloads use schemas.
- [ ] IDs are validated.
- [ ] Database queries use parameterized mechanisms/ORM APIs.
- [ ] No unsafe SQL string concatenation exists.
- [ ] LLM-generated content is treated as untrusted data.

## Prompt injection / LLM security

Check whether untrusted content can manipulate system behavior.

- [ ] User-provided learning material cannot overwrite system instructions.
- [ ] Retrieved content cannot silently modify learner state.
- [ ] LLM output cannot directly perform privileged database operations.
- [ ] Tool access is least-privilege.
- [ ] Structured LLM outputs are validated before execution.

## Coding sandbox security

If coding execution is implemented:

- [ ] User code is isolated.
- [ ] Network access is restricted/disabled unless explicitly required.
- [ ] CPU limits exist.
- [ ] Memory limits exist.
- [ ] Execution timeouts exist.
- [ ] Filesystem access is restricted.
- [ ] Processes cannot escape the sandbox.
- [ ] Arbitrary shell commands cannot execute on the application host.

## Security verdict

```text
SECURITY: PASS / FAIL / PASS WITH WARNINGS
```

Any confirmed credential exposure or unauthorized user-data access is at least `HIGH`, and normally `CRITICAL`.

---

# 4. Efficiency — MEDIUM IMPORTANCE

## Objective

Verify that the application uses database, compute, graph execution, and LLM resources efficiently.

## Database efficiency

- [ ] Queries retrieve only required columns where appropriate.
- [ ] N+1 query patterns are avoided.
- [ ] Foreign keys are indexed where appropriate.
- [ ] Frequently queried fields have appropriate indexes.
- [ ] Large event histories are not loaded unnecessarily.
- [ ] Pagination is used for potentially large datasets.
- [ ] Transactions are scoped appropriately.

Important queries to inspect:

```text
get learner state
get recent events
get assessment history
get concept prerequisites
select next learning activity
```

## LLM efficiency

- [ ] Repeated identical requests are avoided.
- [ ] Prompts contain only necessary learner context.
- [ ] Large histories are not repeatedly sent to the model.
- [ ] Deterministic logic is not delegated to the LLM unnecessarily.
- [ ] Structured generation is preferred over unnecessary conversational calls.
- [ ] Retries do not multiply requests unexpectedly.
- [ ] Timeouts are configured.
- [ ] Model usage is logged for cost/latency analysis.

## LangGraph efficiency

- [ ] Graph nodes do not perform redundant work.
- [ ] State is not unnecessarily copied or enlarged.
- [ ] Loops have bounded execution.
- [ ] Failed nodes can retry without duplicating side effects.
- [ ] Persistence does not serialize unnecessarily large objects.
- [ ] Long-lived data is not stored entirely inside graph state.

## CLI efficiency

For MVP:

- [ ] Startup is reasonably fast.
- [ ] Course state isn't reloaded repeatedly without need.
- [ ] The CLI doesn't make duplicate LLM calls for rendering the same content.

## Efficiency verdict

```text
EFFICIENCY: PASS / FAIL / PASS WITH WARNINGS
```

---

# 5. Testing — MEDIUM IMPORTANCE

## Objective

Verify that the implementation is actually validated and that adaptive-learning behavior is testable independently from LLM variability.

Testing must prioritize deterministic domain behavior.

## Unit tests

At minimum test:

- [ ] mastery calculations
- [ ] confidence calculations
- [ ] concept selection
- [ ] prerequisite selection
- [ ] difficulty selection
- [ ] event creation
- [ ] assessment scoring
- [ ] question selection
- [ ] recommendation scoring
- [ ] learner-state serialization
- [ ] validation failures

## Integration tests

Test:

- [ ] PostgreSQL persistence
- [ ] learner-state persistence
- [ ] assessment flow
- [ ] event persistence
- [ ] LangGraph execution
- [ ] graph checkpoint/resume if implemented
- [ ] API endpoints
- [ ] Groq integration using controlled/mocked responses where appropriate

## End-to-end scenarios

The following scenarios must exist.

### Scenario 1 — New learner

```text
Create learner
→ select course
→ start learning
→ answer questions
→ update mastery
→ select next concept
```

### Scenario 2 — Returning learner

```text
Existing learner
→ return
→ diagnostic
→ update state
→ select new learning path
```

### Scenario 3 — Weak prerequisite

```text
A depends on B
B is weak
A is strong

Expected:
system should consider reinforcing B
```

### Scenario 4 — Strong learner

```text
Learner demonstrates strong mastery

Expected:
system should avoid unnecessary repetition
```

### Scenario 5 — Repeated misconception

```text
Same conceptual misunderstanding appears repeatedly

Expected:
misconception is recorded
and targeted remediation occurs
```

### Scenario 6 — Persistence

```text
Stop application
→ restart
→ load learner
→ state remains correct
```

## LLM testing

Never make correctness depend entirely on a single live LLM response.

Use:

- [ ] mocked structured responses
- [ ] fixed fixtures
- [ ] golden test cases
- [ ] schema validation tests
- [ ] prompt regression tests
- [ ] malformed-output tests

## Evaluation tests

For the adaptive curriculum engine, create fixed scenarios where the expected action is known.

Example:

```json
{
  "concept_states": {
    "classes": 0.32,
    "inheritance": 0.71
  },
  "prerequisites": {
    "inheritance": ["classes"]
  },
  "expected_next_concept": "classes"
}
```

## Testing verdict

```text
TESTING: PASS / FAIL / PASS WITH WARNINGS
```

A feature without tests for its core deterministic behavior must not be marked `DONE`.

---

# 6. Accessibility — MEDIUM IMPORTANCE

## Objective

Ensure the application can eventually support accessible interaction and that accessibility is not blocked by architectural decisions.

For the current MVP, the system is terminal-first, so accessibility review should focus on:

1. CLI usability
2. API/data design that will support an accessible frontend later
3. avoidance of accessibility-hostile assumptions

## CLI accessibility

- [ ] Text output is understandable without color.
- [ ] Important information is not conveyed only through Unicode symbols.
- [ ] Screen-reader-compatible plain text is used where practical.
- [ ] Input prompts are clear.
- [ ] The user can navigate without mouse interaction.
- [ ] Long output has clear section structure.
- [ ] Error messages clearly explain what needs to be corrected.
- [ ] Questions provide sufficient context.
- [ ] Progress is represented textually, not only visually.

Avoid:

```text
████████░░ 80%
```

as the only representation.

Prefer:

```text
Mastery: 80%
```

or provide both.

## Future frontend readiness

Verify that APIs provide semantic information rather than presentation-only output.

For example, APIs should return:

```json
{
  "mastery": 0.8,
  "status": "strong"
}
```

rather than only:

```text
"████████░░"
```

- [ ] API responses contain semantic data
- [ ] Question types are explicit
- [ ] Correctness state is explicit
- [ ] Error states are machine-readable
- [ ] Progress is available numerically
- [ ] Recommendation reasons are structured

## Accessibility verdict

```text
ACCESSIBILITY: PASS / FAIL / PASS WITH WARNINGS
```

---

# Final Review Procedure

The coding agent must perform the following sequence.

## Step 1 — Read the requirement

Read:

- current task requirements
- implementation roadmap
- relevant architecture
- existing tests
- current code

## Step 2 — Trace the feature

Follow the implementation from:

```text
input
→ API/CLI
→ service
→ LangGraph
→ learner model
→ database
→ output
```

Identify where the actual behavior occurs.

## Step 3 — Run tests

Run:

```bash
pytest
```

and any project-specific test commands.

Also run available:

```bash
ruff check .
```

and formatting/type-checking tools configured by the project.

## Step 4 — Inspect runtime behavior

For meaningful features, manually exercise the relevant path.

Examples:

```text
new learner
returning learner
weak concept
strong concept
invalid input
database failure
LLM failure
```

## Step 5 — Review the six criteria

Evaluate:

```text
1. Problem Statement Alignment — HIGH
2. Code Quality             — HIGH
3. Security                 — MEDIUM
4. Efficiency               — MEDIUM
5. Testing                  — MEDIUM
6. Accessibility            — MEDIUM
```

## Step 6 — Fix issues

If defects are found:

1. Fix the defect.
2. Add or update tests.
3. Re-run affected tests.
4. Re-run the broader test suite when appropriate.
5. Re-review the affected criterion.

Do not merely report known defects and mark the task `DONE`.

---

# Final Review Report Format

Every review must produce a report using this structure:

```text
====================================================
ADAPTIVE LEARNING PLATFORM — CODE REVIEW
====================================================

Task:
<task name>

Phase:
<MVP / V1 / V2 / V3 / POST-V3>

Overall Result:
PASS / FAIL / PASS WITH WARNINGS

----------------------------------------------------
1. PROBLEM STATEMENT ALIGNMENT — HIGH
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Findings:
- ...

Evidence:
- file/path:line
- test name
- observed behavior

----------------------------------------------------
2. CODE QUALITY — HIGH
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Findings:
- ...

----------------------------------------------------
3. SECURITY — MEDIUM
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Findings:
- ...

----------------------------------------------------
4. EFFICIENCY — MEDIUM
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Findings:
- ...

----------------------------------------------------
5. TESTING — MEDIUM
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Tests executed:
- ...

Coverage / confidence:
- ...

Missing tests:
- ...

----------------------------------------------------
6. ACCESSIBILITY — MEDIUM
----------------------------------------------------

Status:
PASS / FAIL / PASS WITH WARNINGS

Findings:
- ...

----------------------------------------------------
CRITICAL/HIGH FINDINGS
----------------------------------------------------

1. ...
2. ...

----------------------------------------------------
RECOMMENDED IMPROVEMENTS
----------------------------------------------------

1. ...
2. ...

----------------------------------------------------
VERIFICATION
----------------------------------------------------

Tests:
PASS / FAIL

Lint:
PASS / FAIL

Type checks:
PASS / FAIL / NOT CONFIGURED

Manual smoke test:
PASS / FAIL

----------------------------------------------------
FINAL DECISION
----------------------------------------------------

DONE:
YES / NO

Reason:
...
```

---

# Definition of Review Pass

A task can be considered verified only when:

```text
Problem Statement Alignment = PASS
Code Quality               = PASS
Security                   != FAIL
Efficiency                 != FAIL
Testing                    != FAIL
Accessibility              != FAIL
```

Additionally:

- [ ] No unresolved `CRITICAL` findings
- [ ] No unresolved `HIGH` finding affecting correctness
- [ ] Core behavior has automated tests
- [ ] Relevant tests pass
- [ ] No known data-corruption path exists
- [ ] No known unauthorized-data-access path exists
- [ ] LLM outputs are validated at system boundaries
- [ ] Learner-state updates are deterministic/testable
- [ ] LangGraph orchestration can be traced/debugged

---

# Important Architectural Review Checks

The reviewer must explicitly verify these assumptions throughout the project.

## Learner model vs LLM

Correct:

```text
LLM
 ↓
Interpret/generate evidence
 ↓
Validated structured result
 ↓
Deterministic learner model
```

Incorrect:

```text
LLM
 ↓
"User mastery = 72%"
 ↓
Database
```

## LangGraph vs application state

Correct:

```text
LangGraph
→ workflow state/checkpoint

PostgreSQL
→ durable learner knowledge
→ evidence
→ assessments
→ events
```

Incorrect:

```text
LangGraph state
→ entire permanent learner database
```

## Deterministic curriculum vs LLM recommendation

The LLM may assist with interpretation, but the final recommendation should be explainable and reproducible from learner state and configured policy.

## Advanced methods

The following are intentionally deferred until after V3:

```text
forgetting/retention model
FSRS
SM-2
BKT
IRT
Deep Knowledge Tracing
reinforcement learning
learned pedagogical policies
```

The reviewer must flag premature introduction of these techniques as an architecture concern unless explicitly requested.
