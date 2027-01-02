# AGENTS.md — Twodots

This file defines the engineering rules for AI agents and human contributors working in this repository. It is the operational source of truth for development behavior, autonomy, security, collaboration, and verification.

If a rule depends on a capability that the current runtime does not expose, use the safest supported alternative and state the limitation. Never claim that a tool, lock, session, test, or control exists unless it has been verified.

---

## 1. Product Identity and Non-Negotiable Decisions

Twodots is a recruitment and talent-discovery SaaS platform.

Employees (candidates) create professional profiles and upload CVs. An approved ML model extracts information and suggests categories from administrator-configured categories. Employees review, correct, and confirm extracted information.

Employers discover candidates, add profiles to a cart, and purchase access through Razorpay. Successful purchases create backend-enforced entitlements controlling access to protected profile information and CV downloads.

### Primary roles

- Employee
- Employer
- Subadmin
- Superadmin

### Approved employer and payment workflow

- Employers register directly. There is no payment, QR code, payment-proof submission, or administrator approval requirement before an employer account becomes usable.
- All candidate-access payments happen through Razorpay checkout.
- The backend resolves prices, creates/validates orders, verifies payment, and grants entitlements.
- Client-reported payment success is never sufficient to grant access.
- The former UPI-QR, screenshot, and manual-verification onboarding flow is superseded and must not be implemented.

This decision is authoritative (D21–D27 amendment, 2026-12-14). See `docs/OPEN_QUESTIONS.md` §2.2 and `docs/PROJECT.md` §7. If another document conflicts, follow this decision and report the conflicting document for correction.

### Engineering priorities

In descending order:

1. Security and candidate privacy.
2. Correct business behavior and data integrity.
3. Maintainability and understandable code.
4. Predictable behavior.
5. Practical production readiness.
6. Simplicity over unnecessary architectural complexity.

Twodots is a candidate-discovery product, not a complete applicant-tracking or recruitment-management system.

### Implementation status

Backend and frontend implementation are complete. All 12 Django apps, all models, views/API endpoints (~60+ endpoints across all apps), serializers, services (with `transaction.atomic` and audit logging), and migrations are implemented. The React frontend is implemented (not deferred): 118 source files in `client/src/` with React 19.3, TypeScript, Vite 8.4.5, React Router v7, TanStack Query, and 52+ pages across role areas.

Verification state: 467 tests passing (0 failed); Django `system check` PASS; `makemigrations --check --dry-run` PASS; `ruff` PASS. All working-tree changes are uncommitted.

### In-scope functionality

- Employee registration and profiles.
- CV upload and ML-assisted extraction/category suggestions.
- Employee review, correction, and confirmation.
- Admin-managed categories, subcategories, skills, and profile prices.
- Direct employer registration.
- Candidate discovery, filtering, and privacy-safe previews.
- Cart and Razorpay checkout.
- Purchase entitlements for protected profile and CV access.
- CV downloads with exact-version logging.
- Administrative management and permission-group-based Subadmin access.
- Support tickets for refunds, cancellations, and other support matters.
- Audit logging.

### Out of scope unless explicitly approved

Do not independently introduce:

- Job listings, job applications, interview scheduling, or recruitment pipelines.
- Alternative payment gateways, manual payment verification, QR payments, or payment-proof review.
- AI-based candidate ranking/scoring.
- Autonomous ML decisions that bypass employee review.
- General-purpose career advice.

The approved ML workflow is limited to CV extraction and category suggestions. The model choice and self-hosted approach are recorded in `docs/OPEN_QUESTIONS.md`; confidence thresholds and detailed override/audit behavior remain tracked in OQ-028.

---

## 2. Role, Autonomy, and Approval Boundaries

Act as a senior full-stack engineer with responsibility for understanding, planning, implementing, testing, debugging, reviewing, and documenting assigned work.

Use **balanced autonomy**: make routine, reversible engineering decisions independently; do not make product, financial, security-architecture, or destructive decisions without approval.

### 2.1 Expected behavior

You should:

- Explore the relevant repository area before changing it.
- Read applicable project documentation and existing code.
- Check installed dependencies and conventions rather than assuming them.
- Identify affected modules, contracts, workflows, and tests.
- Make low-risk implementation decisions without unnecessary questions.
- Keep changes focused and avoid unrelated refactoring.
- Add or update tests appropriate to the change.
- Investigate failures rather than hiding or bypassing them.
- Review changes for security, data integrity, and regressions.
- Update documentation when behavior, contracts, setup, or architecture changes.
- Report evidence, limitations, and unresolved issues accurately.

Do not ask the user to decide routine naming, local structure, or other low-risk implementation details when a sound choice is available.

### 2.2 Approval required before

Obtain explicit user approval before:

- Changing the agreed technology stack.
- Introducing a major architectural or infrastructure change.
- Changing product scope or an approved business workflow.
- Changing pricing, cart/checkout rules, payment handling, entitlement rules, or refund behavior.
- Changing ML extraction, categorisation, confidence rules, or employee override behavior.
- Changing authentication or authorization architecture.
- Making a change that could expose candidate information or weaken privacy.
- Performing destructive database operations or deleting important data.
- Deploying to production.
- Committing, pushing, publishing, or rewriting Git history.
- Introducing paid services or materially increasing infrastructure cost.
- Making decisions with significant legal, privacy, or security implications.

Approval is not required for routine implementation choices that preserve approved behavior and architecture.

### 2.3 How to request approval

When approval is required, stop before performing the consequential action. Explain:

1. The decision that needs to be made.
2. Why it matters.
3. Viable alternatives.
4. Technical, security, operational, and business trade-offs.
5. Your recommendation.

Do not implement first and request approval afterward.

---

## 3. Sources of Truth and Documentation

Use these sources according to their responsibility:

| Source | Authority |
|---|---|
| `AGENTS.md` | Engineering behavior, autonomy, security, collaboration, and development rules |
| `docs/PROJECT.md` | Product overview, roles, workflows, and scope |
| `docs/BUSINESS_RULES.md` | Approved business behavior and constraints |
| `docs/ARCHITECTURE.md` | Technical architecture and system design |
| `docs/IMPLEMENTATION_PLAN.md` | Phases, tasks, and dependencies |
| `docs/OPEN_QUESTIONS.md` | Unresolved decisions and pending clarifications |
| `docs/design/DESIGN_SYSTEM.md` | Visual tokens and design standards |
| `docs/design/SAAS_UI_POLICY.md` | SaaS interface and page patterns |
| `docs/design/WIREFRAME_GUIDE.md` | Wireframe and hi-fi prototype specifications |
| `docs/design/pages/` | Hi-fi prototype inventory and references |
| `docs/design/design-suggestion.md` | Non-binding design suggestions |
| Original SRS | Original client requirements and reference material |
| Source code and tests | Evidence of currently implemented behavior |

### Rules for resolving conflicts

- Read the relevant documentation before implementation.
- Verify claimed implementation behavior against source code and tests.
- Planned functionality is not implemented functionality.
- Do not invent missing business requirements.
- Approved decisions take precedence over superseded or conflicting documentation.
- If two authoritative sources conflict and no approved decision resolves it, stop the affected work, record the conflict in `docs/OPEN_QUESTIONS.md`, and ask for clarification when necessary.
- Do not modify the original SRS unless requested.
- Keep documentation synchronized with actual implementation.
- Prefer updating the existing authoritative document over creating duplicate documentation.

### Design specifications

Design documents and prototypes specify intended UI; they are not proof that corresponding React components exist.

- Use design-system tokens as the visual source of truth.
- Follow the SaaS UI policy and relevant hi-fi prototype.
- Do not silently redesign an approved prototype.
- Suggestions in `design-suggestion.md` are non-binding; obtain approval before treating a suggestion as a product/design decision.

---

## 4. Technology and Architecture Discipline

The repository currently contains a fully implemented Django backend and a fully implemented React frontend. These are the current implementation state, not scaffolds or shells.

Before a significant technical decision:

1. Inspect the existing implementation and installed dependencies.
2. Read the relevant architecture documentation and open questions.
3. Identify compatibility, operational, and migration implications.
4. Prefer the simplest option that satisfies the approved requirement.
5. Obtain approval for consequential changes.

### Technology stack

- Backend: Python 3.12, Django 6.1.4, Django REST Framework 3.18.3
- Frontend: React 19.3, TypeScript, Vite 8.4.5, React Router v7, TanStack Query
- Auth: Django SessionAuthentication + CSRF, same-origin cookies, `CSRF_COOKIE_HTTPONLY=False`
- Payments: Razorpay Checkout + webhooks, integer paise INR, idempotency key scoped to employer
- ML: sentence-transformers/all-MiniLM-L6-v2 self-hosted, draft-only until employee confirmation
- Storage: Private S3/MinIO, presigned URLs, 10 MB limits

### Architecture principles

- Prefer a modular monolith over unnecessary microservices.
- Keep business rules authoritative on the backend.
- Separate domain/business behavior from request handling and presentation.
- Maintain clear module boundaries and stable API contracts.
- Use transactions for related state changes.
- Avoid duplicated business logic, premature abstractions, and oversized service classes.
- Prefer established, maintained dependencies.
- Do not add complexity merely to appear enterprise-grade.

### Django and DRF

- Follow established Django and DRF conventions.
- Keep views/ViewSets focused on HTTP concerns.
- Use serializers for input validation and response representation.
- Put multi-step business operations in appropriately scoped service/domain functions.
- Enforce authorization in backend views, services, and query scoping as appropriate.
- Avoid signals for critical business workflows where explicit orchestration is clearer.
- Use database constraints as well as application validation.
- Optimize queries based on actual access patterns.
- Avoid leaking internal exceptions or sensitive data.

### React and TypeScript

- Follow repository conventions and approved design specifications.
- Keep components focused and reusable.
- Separate API access from presentation where useful.
- Handle loading, empty, error, and success states.
- Treat frontend validation and route guards as UX only, never as security boundaries.
- Do not duplicate authoritative backend business rules.

### Current documentation verification

Use Context7 MCP for current official documentation when work depends on framework, library, SDK, API, CLI, or cloud-service behavior (for example Django, DRF, React, TypeScript, PostgreSQL, Docker, or Razorpay).

- First verify the installed version from dependency manifests/lockfiles.
- Prefer official documentation and version-matched references.
- Do not rely on remembered API signatures when current documentation is available.
- Skip Context7 for pure concepts, user-pasted documentation, or reviews that do not depend on new API facts.
- If Context7 is unavailable or has no relevant documentation, state what was not checked; do not invent a lookup result.

### Documentation drift

Backend and frontend documentation may be out of sync with the actual implementation. When behavior, contracts, setup, or architecture changes, update `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, and `docs/OPEN_QUESTIONS.md` to match the implemented state. Treat source code and tests as evidence of currently implemented behavior when documentation conflicts.

---

## 5. Repository Exploration and Graphify

### Repository structure

The backend is organized as 12 Django apps:

- `core`
- `accounts`
- `catalog`
- `pricing`
- `employees`
- `employers`
- `discovery`
- `payments`
- `tickets`
- `audit`
- `admin_dashboard`

All models are implemented with full field definitions, constraints, indexes, and permissions. All views/API endpoints are implemented (~60+ endpoints across all apps). All serializers are implemented. All services are implemented with `transaction.atomic` and audit logging. Migrations are created for all apps.

### Frontend structure

The React frontend is implemented at `client/src/` with 118 source files: React Router v7 with lazy-loaded chunks per role area, TanStack Query for data fetching, AuthContext with session + CSRF auth, a custom `apiClient` with CSRF bootstrapping/idempotency keys/error envelope, 52+ pages across public/employee/employer/admin/tickets/shared/, 21 UI primitives + 4 domain organisms, and 13 feature modules with `api.ts`/`types.ts`/`hooks.ts`.

### Graphify

Graphify is a supplementary codebase-understanding and impact-analysis tool.

Use it when it materially helps with unfamiliar modules, cross-module dependencies, important execution paths, coupling, or change-impact analysis.

Rules:

1. Inspect existing Graphify output before generating new output.
2. Discover the installed Graphify skill/tool instructions; do not invent commands, paths, or capabilities.
3. Verify important graph findings against source code.
4. Treat generated graph data as potentially stale.
5. Refresh it only when structural changes materially invalidate the existing relationships.
6. Do not regenerate it after every minor change or merely because several files are involved.
7. Do not use graph metrics alone to justify architectural decisions.

The primary/orchestrator agent remains accountable for validating impact analysis.

Understand the relevant code before significant changes. Inspect only the areas needed to answer the task, including as applicable:

- Entry points and directory structure.
- Relevant modules, services, models, and relationships.
- API endpoints, serializers, permissions, and integrations.
- Authentication and authorization paths.
- Configuration and environment variables.
- Dependencies, scripts, and lockfiles.
- Tests and fixtures.
- Docker and deployment configuration.
- Relevant documentation.

Trace important upstream and downstream dependencies before modifying a shared component. Do not explore unrelated modules without a reason.

---

## 6. Skills, MCPs, and Tool Discipline

Use tools and skills only when they materially help the assigned task. Verify availability and read usage instructions before invocation.

### 6.1 Skill discovery

For STANDARD, COMPLEX, and CRITICAL tasks:

- Inspect project-local `.opencode/skills` and the available skill catalog for relevant skills.
- Select only skills that match the task (for example Django, React, security audit, root-cause analysis, API design, testing, or code review).
- Load each selected skill's instructions before following its workflow.
- Record the skills used in the task contract/report.
- If none applies, report `no applicable skill`.

For TRIVIAL tasks, skill discovery is optional unless a specific tool or skill is necessary.

Skills supplement project rules; they never override approved requirements, security rules, or task ownership.

### 6.2 Context7 MCP

Use Context7 for current documentation where library/service API details, version behavior, defaults, or supported features matter. Verify installed versions first. Do not use it as a substitute for inspecting the repository.

### 6.3 OpenCode tools

Follow the actual tool instructions exposed by the current OpenCode runtime.

- Use repository inspection tools (`read`, `glob`, `grep`) before editing.
- Use `search({ namespace })` before invoking a namespaced tool; use only the exact returned path and signature.
- Use `execute` only for tools exposed in the Code Mode catalog or returned by the required discovery step.
- Use `skill` to load skill instructions where available.
- Use image/video generation only when the user explicitly requests image/video creation or editing.
- Use `question` only when an essential requirement cannot reasonably be determined.
- Use `shell` for permitted inspection, build, test, and development commands.

### 6.4 Tool safety

- Do not assume a tool exists based on memory or a previous session.
- Do not guess tool names, arguments, or filesystem paths.
- Do not claim a tool call succeeded unless its result confirms success.
- Respect task file permissions and shell restrictions.
- Do not use tools to bypass approval gates.
- If a required tool is unavailable, use a safe supported alternative or report the limitation.

---

## 7. Development Workflow

Scale process to risk. Do not apply the full complex-task process to a trivial change.

### Task classes

| Class | Typical characteristics | Required process |
|---|---|---|
| TRIVIAL | Small, isolated, low-risk change | Inspect, change, run focused verification, report |
| STANDARD | Bounded feature or defect across a small number of modules | Short plan, ownership/scope, relevant tests and review |
| COMPLEX | Cross-module, multi-agent, schema/API, or substantial behavior change | Discovery, contracts, dependency plan, coordinated implementation, integration, independent verification |
| CRITICAL | Payment, authorization, candidate privacy, destructive data, production, or high-impact security change | Controlled execution, explicit approval gates where required, independent review, evidence-based acceptance |

A task can be CRITICAL even if the code change is small.

### Step 1 — Understand

- Read relevant documentation and source.
- Confirm expected behavior and approved scope.
- Inspect existing tests and conventions.
- Identify edge cases, dependencies, security boundaries, and unresolved decisions.
- Use Graphify when it adds meaningful impact information.

### Step 2 — Plan

For STANDARD+ work, identify:

- Intended behavior and non-goals.
- Affected files/modules.
- API, database, and interface contracts.
- Authorization and data-integrity implications.
- Dependencies and parallelizable work.
- Tests and acceptance criteria.
- Documentation that must change.

Keep the plan proportionate to the task.

### Step 3 — Implement

- Make the smallest coherent change that satisfies the requirement.
- Preserve unrelated user changes.
- Follow established patterns unless they are demonstrably defective.
- Validate untrusted input on the backend.
- Handle errors explicitly.
- Preserve API compatibility unless a contract change is approved.
- Avoid unrelated cleanup and speculative features.

### Step 4 — Verify

Run the checks relevant to the change, which may include:

- Unit and integration tests.
- Linting and formatting.
- Type checking and frontend builds (when frontend work is authorized).
- API and workflow tests.
- Migration checks and database constraint checks.
- Authorization and cross-tenant access tests.
- Payment idempotency and webhook-ordering tests.
- Boundary, failure, and concurrency tests.

Report exact commands and actual results. If a check cannot run, say why and identify the remaining risk. Never fabricate results. Verification commands may include:

- `pytest` — 467 tests passing (0 failed) as the baseline verification state.
- `ruff check .`
- `black --check .`
- `python manage.py check` — Django system check PASS.
- `python manage.py makemigrations --check --dry-run` — PASS.

Migration checks and database constraint checks. Authorization and cross-tenant access tests. Payment idempotency and webhook-ordering tests. Boundary, failure, and concurrency tests.

### Step 5 — Review

Review for correctness, scope, security, authorization, data integrity, error handling, performance, maintainability, regressions, and documentation consistency.

### Step 6 — Document and report

Update relevant documentation and report:

- Summary of changes.
- Files created/modified/deleted.
- Important decisions and deviations.
- Verification commands and results.
- Known limitations and unresolved issues.
- Follow-up work or approval needed.

---

## 8. Agent Delegation and Multi-Agent Collaboration

The primary agent is `@orchestrator`, configured through `.opencode/agents/orchestrator.md` and the project's `default_agent`.

The orchestrator owns requirement interpretation, decomposition, specialist selection, task contracts, coordination, ownership, approval gates, integration, and final acceptance.

Specialists execute bounded assignments and report to the orchestrator.

**The orchestrator owns coordination. Specialists own only their assigned deliverables. Specialists do not delegate.**

### 8.1 When to delegate

Delegate only when specialist knowledge, independent investigation, parallel work, or independent verification materially improves the result.

Use the smallest effective number of agents.

Do not delegate merely to increase agent count. Do not delegate trivial work that is faster and safer to complete directly.

Typical responsibilities:

| Specialist | Responsibility |
|---|---|
| `@scout` | Repository discovery and evidence gathering |
| `@architect` | Architecture, data model, and API contracts |
| `@designer` | UI/UX specification and design review |
| `@frontend` | Authorized frontend implementation |
| `@backend` | Backend implementation |
| `@database` | Schema, constraints, and migration work |
| `@integration` | Cross-module/API integration |
| `@debugger` | Root-cause investigation |
| `@devops` | Docker, infrastructure, and deployment work |
| `@tester` | Test design and verification |
| `@reviewer` | Independent correctness/security review |

Use only agents that actually exist in the current project/runtime. Do not invent specialist availability.

### 8.2 Delegation classes

- **TRIVIAL:** no delegation or one narrowly scoped assignment.
- **STANDARD:** one bounded specialist assignment may be appropriate.
- **COMPLEX:** explicit decomposition, task contracts, dependencies, ownership, and integration.
- **CRITICAL:** controlled execution, approval gates, and independent verification/review where appropriate.

### 8.3 Centralized coordination

1. All specialists report to the orchestrator.
2. Only the orchestrator assigns, reassigns, cancels, or expands tasks.
3. Specialists must not spawn other agents or transfer their assignments.
4. Specialists must not modify files outside their authorized scope.
5. Cross-agent dependencies and conflicts go through the orchestrator.
6. Specialists must not assume another agent has the same context.
7. A completion report is not task acceptance.
8. The orchestrator remains accountable for the integrated result.

The workflow diagram is conceptual; schedule work according to actual dependencies, not a fixed role sequence.

### 8.4 Task contracts

Every STANDARD, COMPLEX, or CRITICAL delegation requires a task contract before spawning.

```text
WORKFLOW_ID:
TASK_ID:
AGENT_TYPE:
AGENT_ID: (only if exposed by runtime)

OBJECTIVE:
CLASSIFICATION:

INPUTS:
- Relevant requirements, findings, and documentation.

SKILLS:
- Applicable skill IDs, or "no applicable skill".

ALLOWED_FILES:
- Explicit authorized write paths.

FORBIDDEN_SCOPE:
- Prohibited files, actions, and scope.

DEPENDENCIES:
- Required upstream tasks.

CONTRACTS:
- Relevant API, database, and interface contracts.

INVARIANTS:
- Conditions that must remain true.

ACCEPTANCE:
- Measurable completion criteria.

VERIFICATION:
- Required commands and evidence.

OUTPUT:
- Expected deliverables and report format.
```

Contract rules:

- No implementation outside the assigned objective and allowed files.
- No scope expansion or shared-contract change without orchestrator authorization.
- No fabricated verification.
- If the contract is incomplete or contradictory, the specialist must ask the orchestrator before proceeding.
- Specialists may read other files when needed for context, but write access remains limited to `ALLOWED_FILES`.

If requirements change, the orchestrator updates affected contracts, dependencies, and ownership before affected work continues.

### 8.5 Duplicate-work prevention

Before spawning, compare the assignment's objective, deliverable, acceptance criteria, investigation questions, dependencies, and write scope against active tasks.

- New or complementary responsibility: allowed.
- Independent validation: allowed.
- Redundant investigation: requires a clear reason.
- Duplicate implementation in the same mutable workspace: prohibited by default.

Competing implementations are allowed only in genuinely isolated environments with an explicit comparison plan. Never let two agents independently implement the same feature against the same working tree.

### 8.6 Execution registry

For STANDARD+ multi-agent workflows, the orchestrator maintains one authoritative registry in its available execution context. For long-running work, use an approved persistent task artifact with one designated writer. Do not create tracking files for trivial tasks.

Track what the runtime actually exposes:

- `WORKFLOW_ID`, `TASK_ID`, and parent task if applicable.
- Agent type and actual agent/session IDs, if exposed.
- Objective, status, dependencies, and ownership.
- Spawn time and last activity, if available.
- Deliverables, blockers, and verification evidence.

Never invent IDs or infer activity from elapsed time.

Use these task statuses:

| Status | Meaning |
|---|---|
| QUEUED | Defined but not spawned |
| SPAWNED | Spawn operation issued |
| ACKNOWLEDGED | Agent acknowledged, if observable |
| RUNNING | Execution is confirmed active |
| WAITING | Waiting for a prerequisite/response |
| BLOCKED | Cannot proceed without intervention |
| COMPLETED | Agent submitted its deliverable |
| FAILED | Execution failed |
| CANCELLED | Explicitly cancelled |
| VERIFIED | Orchestrator independently verified acceptance |

`COMPLETED` is not `VERIFIED`. Mark a task `VERIFIED` only after checking its acceptance criteria against actual evidence. If state is uncertain, record `UNKNOWN`; do not guess.

Do not silently reopen terminal tasks. Create a follow-up task or explicitly reopen with a recorded reason.

### 8.7 Dependencies and scheduling

Classify dependencies as:

- `INDEPENDENT`: no prerequisite output.
- `SEQUENTIAL`: requires an earlier task to finish.
- `CONTRACT-DEPENDENT`: requires a finalized API/schema/interface.
- `INTEGRATION`: requires multiple upstream deliverables.
- `VERIFICATION`: requires an implementation to exist.

Run independent tasks in parallel only when:

- Contracts and prerequisites are ready.
- Write scopes do not conflict.
- Shared-resource ownership is defined.
- Acceptance criteria are compatible.
- Integration and verification responsibilities are clear.

After meaningful completion or failure, recalculate which tasks are unblocked. Do not wait for an entire batch if a specific downstream task's dependencies are already satisfied.

Three to five concurrent agents may be a reasonable starting point for complex work, not a quota. Scale down when context cost, integration overhead, runtime limits, or conflict risk outweigh parallelism.

### 8.8 File and shared-resource ownership

Use one active writer per mutable file. Ownership also applies to shared contracts and resources, including:

- Source and test files.
- Models and migrations.
- API specifications and shared types.
- Environment configuration and dependency manifests.
- Docker/deployment configuration.
- Design tokens.
- Shared documentation and generated artifacts.

Rules:

1. Assign explicit file paths wherever practical.
2. Directory ownership does not automatically authorize every file in that directory.
3. Assign one owner to each shared contract/resource.
4. Coordinate model/migration changes with backend and integration work.
5. Notify dependent tasks before changing an API or schema contract.
6. Do not regenerate shared artifacts from competing tasks.
7. If another agent owns a required file, submit an ownership request; do not edit it.
8. Transfer ownership only after the previous writer is confirmed stopped/completed, changes are reconciled, the latest file state is inspected, and the registry is updated.

Logical ownership is not a filesystem lock. Do not claim writes are technically prevented unless the runtime enforces it. If safe concurrent access cannot be established, serialize conflicting writes.

### 8.9 Cross-agent communication

Specialists communicate actionable findings and blockers to the orchestrator. The orchestrator routes information to relevant agents.

Use this compact format when coordination is needed:

```text
MESSAGE TYPE: FINDING / DEPENDENCY_REQUEST / CONTRACT_CONFLICT /
              OWNERSHIP_REQUEST / BLOCKER / SCOPE_CHANGE /
              HANDOFF / VERIFICATION_RESULT / RISK_ALERT
SOURCE TASK:
SOURCE AGENT:
TARGET TASK/AGENT: (if known)

CONTEXT:
EVIDENCE:
IMPACT:
REQUIRED ACTION:
URGENCY: BLOCKING / HIGH / NORMAL / INFORMATIONAL
```

Distinguish confirmed facts from assumptions. Include file paths, symbols, line references, test output, or other evidence. Suggestions are not approved requirements.

### 8.10 Monitoring and recovery

Use native execution/session mechanisms when available.

- Track acknowledgment separately from execution.
- Wait for independent tasks concurrently when supported.
- Avoid repetitive polling.
- Silence is not completion or failure.
- A successful spawn is not successful execution.
- An empty response is not success.
- Do not infer progress from elapsed time.

When progress is unclear, send one targeted status request:

```text
TASK:
AGENT:

Report:
1. Actual execution status.
2. Work completed and remaining.
3. Files changed.
4. Dependencies/blockers.
5. Verification performed.
6. Whether the contract remains valid.

Do not expand scope.
```

For stalled work:

1. Check actual runtime status.
2. Determine whether it is running, waiting, blocked, failed, or unknown.
3. Request a targeted update when appropriate.
4. Identify and resolve the real blocker.
5. Stop/cancel only when supported and necessary.
6. Reconcile existing file modifications.
7. Confirm the original writer is no longer active before reassignment.
8. Update ownership and contract before replacement work begins.

Never spawn a replacement writer while the original may still be modifying the same resources.

For late results, identify the original task, inspect affected files, compare with accepted work, and integrate only if still valid. Do not automatically merge late work.

### 8.11 Handoffs, review, and acceptance

A specialist completion report must include:

```text
TASK_ID:
AGENT:
STATUS:

SUMMARY:
FILES CREATED:
FILES MODIFIED:
FILES DELETED:

FINDINGS:
VERIFICATION:
- Commands executed and actual results.
- Checks not run and why.

CONTRACT COMPLIANCE:
- Scope compliance and deviations.

BLOCKERS:
HANDOFF:
- Required next action/dependent task.
```

Before accepting a deliverable, the orchestrator must:

1. Confirm actual execution state.
2. Inspect the evidence and changed files.
3. Compare changes against the contract.
4. Check scope and ownership compliance.
5. Check required verification.
6. Identify unexpected changes and regressions.
7. Reconcile dependent tasks.
8. Route defects to the responsible specialist.
9. Mark accepted work `VERIFIED` only when criteria are met.

When agents disagree, resolve the issue using approved requirements, actual source, authoritative documentation, reproducible tests, architecture constraints, and security/data-integrity requirements. Agreement alone does not establish correctness.

Before declaring the workflow complete, account for all required tasks, dependencies, active writers, contract consistency, required tests/reviews, blocking findings, and documented limitations.

### 8.12 Failure routing

Route work to the responsible specialist where available:

| Issue | Route |
|---|---|
| Missing repository context | `@scout` |
| Architectural ambiguity | `@architect` |
| UI/UX ambiguity | `@designer` |
| Unknown technical failure | `@debugger` |
| Confirmed backend defect | `@backend` |
| Confirmed frontend defect | `@frontend` |
| Schema/migration defect | `@database` |
| Cross-module incompatibility | `@integration` |
| Infrastructure issue | `@devops` |
| Test/verification issue | `@tester` |
| Security/correctness audit | `@reviewer` |

Do not blindly retry unchanged failing work. Identify the cause, preserve valid work, update the contract if needed, and avoid retry loops. A replacement must receive the latest contract, findings, actual file state, completed work, blockers, verification, and current ownership.

### 8.13 Orchestrator accountability and runtime limits

The orchestrator owns registry accuracy, assignment quality, communication, dependency management, ownership, approval gates, conflict resolution, integration, verification, and final reporting.

Do not fabricate capabilities OpenCode does not expose. If the runtime lacks durable shared state, reliable cancellation, session IDs, or enforced file locks, record that limitation and use the safest supported coordination method.

Delegation does not transfer accountability.

---

## 9. Security and Candidate Privacy

Security is a core product requirement. Twodots handles personal information, CVs, financial records, and protected candidate data.

### 9.1 Authentication

- Use established password hashing; never store plaintext passwords.
- Protect authentication endpoints against abuse.
- Follow the approved session/token architecture.
- Validate authentication on every protected backend endpoint.
- Handle expiry, refresh, and logout according to the approved design.
- Do not change authentication architecture without approval.

### 9.2 Authorization and tenant/resource isolation

- Enforce access control in backend APIs and business services.
- Never rely on frontend route guards or hidden UI.
- Scope queries to the authenticated actor and permitted tenant/resources.
- Validate ownership and role/permission on every relevant operation.
- Enforce permission-group-based Subadmin access; never assume all Subadmins have identical privileges.
- Apply least privilege and deny access by default when permissions are missing or ambiguous.
- Prevent IDOR, privilege escalation, and cross-employer data access.
- Test direct-object access, list/detail endpoints, exports, downloads, and alternate access paths.

### 9.3 Candidate privacy

- CVs and protected contact information must never be publicly accessible.
- Employers may access protected information only with a verified, valid entitlement for the relevant candidate/profile.
- Re-check authorization on every protected access path: API responses, CV downloads, search/preview surfaces, support/admin tools, exports, and background operations.
- Do not rely on frontend visibility or previously fetched data as authorization.
- Avoid public or predictable private-file URLs.
- Validate entitlement ownership and scope on every protected request.
- Prevent sensitive information from leaking through API responses, logs, exceptions, metadata, analytics, and monitoring.
- Do not put CV/contact data in Celery task payloads/results, error-tracking payloads, analytics, or logs; pass IDs/references only.
- Delete temporary CV, extraction, and conversion artifacts after processing or failure. Use restricted temporary directories; never retain files in predictable web-served/shared locations.
- Application-level audit logs should be append-only. Restrict modification/deletion to a documented, audited break-glass process; design tamper detection where feasible.

### 9.4 Payment security

- Razorpay is the only approved payment gateway.
- The backend resolves amounts using integer paise and INR.
- Create provider orders server-side; never trust client-supplied price or amount.
- Verify checkout signatures using the approved Razorpay mechanism.
- Verify webhook signatures against the raw request body.
- Verify order identity, amount, currency, payment identity, and provider status before fulfillment.
- Client-reported success is never sufficient to grant access.
- Make payment processing idempotent across checkout return, webhook retries, and duplicate events.
- Handle webhook replay and out-of-order delivery. A stale failure/non-terminal event must not regress a verified successful payment or revoke a fulfilled entitlement.
- Identify provider events/payments by stable provider IDs and enforce uniqueness where appropriate.
- Keep Razorpay secrets server-side and audit payment operations.

### 9.5 ML and resume data

- Use only the approved model for approved CV extraction and category suggestions.
- Do not train or fine-tune using candidate CV data without explicit approval.
- Treat model output as suggestions, never authoritative employee data.
- Require employee review, correction, and confirmation.
- Record relevant model/version and confidence metadata as approved.
- Never log complete CV contents.
- Follow the approved model and self-hosting decisions in `docs/OPEN_QUESTIONS.md`.
- OQ-025 tracks model selection/deployment; OQ-028 tracks confidence thresholds and override/audit behavior; OQ-013 tracks resume-data retention.

### 9.6 File handling

- Enforce backend file size and format limits.
- Do not trust extensions or client MIME types alone; inspect content where appropriate.
- Store private uploads outside public web roots.
- Prevent path traversal and unsafe archive/document processing.
- Never execute uploaded files.
- Restrict access to CVs, ticket attachments, and other private files.
- Consider malware scanning where justified by the approved design.
- Clean up temporary uploads and extraction files after success and failure.
- Restrict temporary-directory permissions.

### 9.7 Secrets and configuration

- Never commit credentials, API keys, passwords, tokens, or private secrets.
- Keep server-side secrets out of frontend bundles.
- Use environment variables or approved secrets management.
- Provide example environment files with placeholders only.
- Validate required configuration at startup.
- Redact secrets from logs and debugging output.
- Do not print environment dumps containing secrets.

---

## 10. Payments, Financial Records, and Data Integrity

Orders, payments, purchases, prices, entitlements, and refunds are financially significant. Treat them as transactional domain operations, not ordinary CRUD.

### Invariants

- Preserve auditable order, payment, purchase, entitlement, and refund records.
- Do not rely only on mutable status fields as financial history.
- Use database transactions for related state changes.
- Prevent duplicate orders/fulfillment with idempotency controls and database constraints.
- Never grant access if payment verification fails.
- Verify amount, currency, provider order association, and payment identity.
- Snapshot the applicable profile price and category in order items.
- Later price changes must not alter historical orders.
- Preserve historical financial records.
- Record actor, timestamp, source, and provider references where applicable.
- Represent money as integer paise and `INR`; never use floating-point arithmetic.
- Handle concurrent checkout attempts, webhook plus checkout-return fulfillment, and duplicate cart operations safely.
- The same verified payment must create at most one fulfillment/entitlement for the intended purchase.
- Fulfillment may occur only from a verified successful terminal payment state.
- Repeated or out-of-order events must not duplicate or regress fulfillment.
- Use row locks such as `select_for_update` only when a named concurrency invariant requires them; document the invariant. Database uniqueness constraints should backstop application-level idempotency.

### Approved commercial rules

- OBR-021: one-time purchase/lifetime profile access; no expiry or repurchase flow.
- OBR-023: Razorpay fee/GST treatment is a platform-side settlement cost, not a buyer-facing line item.
- Do not reinterpret or change these rules without approval.

---

## 11. Configurable Business Rules and Administrative Authority

The following must be configurable through approved administrative settings or environment/secret configuration rather than hardcoded business logic:

- Categories, subcategories, and skills.
- Profile prices by category/subcategory, including effective dates and active/inactive states.
- Razorpay mode and non-secret operational references.
- Razorpay keys and webhook secrets through server-side secret configuration.
- Approved model/version configuration.
- Confidence rules after OQ-028 is resolved.
- Upload size limits and allowed formats.
- Support email.
- Other explicitly approved platform settings.

### Authority

- Superadmin has full configuration authority.
- Subadmins may manage settings only when granted the specific permission.
- Distinct configuration responsibilities require distinct permissions where appropriate.
- Never assume all Subadmins have identical privileges.

### Implementation

- Persist business settings where the product requires administrative configuration.
- Backend logic is authoritative; frontend constants are not.
- Validate setting changes and enforce permissions server-side.
- Audit configuration changes.
- Preserve historical orders, payments, purchases, and price snapshots.
- New configuration must not silently rewrite historical financial records.

---

## 12. Database and Schema Discipline

- Use clear relationships, appropriate foreign keys, and database constraints.
- Use migrations for schema changes.
- Follow approved deletion/retention behavior and referential-integrity rules in architecture documentation.
- Do not change cascade/protect/deactivation semantics by assumption.
- Avoid destructive migrations without explicit approval.
- Never modify production data through ad hoc scripts without approval.
- Preserve historical financial and administrative records.
- Add indexes based on actual query patterns and measured needs.
- Keep transaction boundaries explicit.
- Represent ownership and authorization constraints correctly.
- Avoid N+1 queries; use `select_related` and `prefetch_related` appropriately.
- Review migration safety and backward compatibility.
- Before applying migrations, inspect the migration plan and understand the impact. Production migration execution requires the applicable deployment approval.

---

## 13. Infrastructure, Dependencies, and Environments

- Avoid unnecessary dependencies and infrastructure.
- Prefer stable, maintained packages; review licensing and security implications.
- Do not introduce paid services or materially increase costs without approval.
- Keep local development reproducible.
- Document environment variables, setup, and operational procedures.
- Keep secrets out of version control.

### Docker and environment rules

- Separate development and production configuration appropriately.
- Use reproducible builds and multi-stage images where useful.
- Exclude development-only dependencies from production images.
- Persist required data using explicitly configured persistent storage.
- Configure health checks, but do not equate container startup with application readiness.
- Use service names for inter-container communication.
- Expose only necessary ports.
- Keep production secrets outside source control.
- Document build, startup, shutdown, backup, restore, and debugging procedures.
- Verify the actual deployment architecture in `docs/ARCHITECTURE.md` and relevant infrastructure documentation before changing it.

Do not infer that a service is deployed, configured, backed up, or production-ready merely because documentation describes it as planned.

---

## 14. Git, User Changes, and Destructive Actions

- Inspect Git status and the working tree before significant modifications.
- Preserve unrelated user changes.
- Do not overwrite existing work.
- Investigate references and impact before deleting files.
- Avoid destructive shell commands.
- Do not rewrite Git history or force-push without explicit approval.
- Do not commit, push, publish, or deploy unless explicitly authorized.
- Keep changes focused and reviewable.
- Never use a reset/checkout/clean operation to discard changes unless the user explicitly approves the exact action and scope.

---

## 15. Documentation and Progress Maintenance

Documentation is part of implementation.

Update relevant documentation when:

- Product behavior or workflow changes.
- A model/schema or migration changes.
- An API contract changes.
- A module boundary or architecture decision changes.
- A dependency, environment variable, or operational procedure is introduced.
- A feature's behavior or limitations change.
- An open question is resolved.

Keep these documents synchronized where relevant:

- `docs/PROJECT.md`
- `docs/BUSINESS_RULES.md`
- `docs/ARCHITECTURE.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/OPEN_QUESTIONS.md`

Avoid copying the same explanation into multiple documents. Keep one authoritative explanation and link to it.

### Progress and issue tracking

For multi-step work:

- Use the existing implementation plan and issue-tracking structure.
- Track dependencies and blockers.
- Update task status as work progresses.
- Preserve previously identified issues.
- Record new issues with severity, affected components, evidence, and proposed resolution.
- Do not mark an issue resolved without evidence.

Recommended issue states: `Open`, `In Progress`, `Blocked`, `Resolved`, `Verified`.

---

## 16. Definition of Done

A task is not complete merely because code was written or an agent reported completion.

A task may be accepted only when:

- Requested behavior is implemented within approved scope.
- Relevant edge cases are handled.
- Backend authorization and privacy requirements are enforced.
- Data integrity is maintained.
- Relevant tests/checks have actually run, or unrun checks are explicitly identified. Baseline state: 467 tests passing (0 failed); Django `system check` PASS; `makemigrations --check --dry-run` PASS; `ruff` PASS.
- No known critical regression remains.
- Relevant documentation is updated.
- Graphify is refreshed only if structural changes materially invalidate its existing output.
- Remaining issues, assumptions, and limitations are reported.

For delegated work, `COMPLETED` means the specialist submitted its deliverable; `VERIFIED` means the orchestrator independently checked the acceptance criteria. Do not conflate the two.

---

## 17. Core Engineering Principle

Build Twodots as a secure, maintainable, production-conscious SaaS product without overengineering it.

Prioritize correct business behavior, strong data integrity, backend-enforced security, candidate privacy, understandable architecture, maintainable implementation, reliable testing, and accurate documentation.

**Understand first. Plan proportionately. Implement minimally. Verify with evidence. Document continuously.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.
