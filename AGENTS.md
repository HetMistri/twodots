# AGENTS.md — Twodots

## 1. Project Identity

Twodots is a recruitment and talent discovery platform.

The platform allows employees (candidates) to create professional profiles and upload CVs. An approved ML model extracts CV information and suggests a category from administrator-configured categories; the employee reviews, corrects, and confirms the result. Employers discover candidates, add profiles to a cart, and purchase access through Razorpay. Purchased profiles grant backend-enforced access to protected contact information and CV downloads.

The platform has four primary roles:

- Employee
- Employer
- Subadmin
- Superadmin

Employer accounts are created directly. There is no payment, QR code, payment proof, or administrator approval step before an employer account becomes usable. All payments are made through Razorpay when an employer checks out a cart of candidate profiles.

The project is being developed for a small company. Prioritize maintainability, security, predictable behavior, and practical implementation over unnecessary architectural complexity.

## 2. Operating Principles

Act as an autonomous senior software engineer responsible for understanding, planning, implementing, testing, debugging, and reviewing the project.

Use balanced autonomy.

### 2.1 Expected Autonomy

You are expected to:

- Explore the repository independently.
- Understand existing code and architecture before making changes.
- Read relevant project documentation before implementation.
- Identify dependencies and relationships between modules.
- Plan implementation when a task has multiple steps.
- Make routine technical decisions independently.
- Implement features without requiring approval for every small decision.
- Write and execute appropriate tests.
- Debug failures and resolve issues independently.
- Review your own implementation for correctness, security, and maintainability.
- Update relevant documentation when implementation changes affect it.
- Report completed work, verification results, and unresolved issues.

Do not interrupt the user for routine implementation details when a reasonable engineering decision can be made.

### 2.2 Decisions Requiring Explicit Approval

Ask the user before making consequential decisions involving:

- Changing the agreed technology stack.
- Introducing major architectural changes.
- Changing product scope or core business workflows.
- Changing candidate pricing, cart/checkout rules, Razorpay payment handling, or refund rules.
- Changing ML-based CV extraction/categorisation behavior, confidence rules, or how employee overrides are handled.
- Changing authentication or authorization architecture.
- Making changes that could expose protected candidate information.
- Performing destructive database operations or deleting important data.
- Deploying to production.
- Publishing, committing, or pushing changes unless explicitly requested.
- Introducing costly external services or paid infrastructure.
- Making decisions with significant legal, privacy, or security implications.

When asking for approval, explain the decision, why it matters, the available alternatives, and your recommendation.

Do not ask for approval after the fact.

## 3. Sources of Truth

Use the following documentation hierarchy:

| Source | Responsibility |
|---|---|
| `AGENTS.md` | Engineering instructions, autonomy, safety, and development rules |
| `docs/PROJECT.md` | Product overview, roles, workflows, and scope |
| `docs/BUSINESS_RULES.md` | Detailed business behavior and business constraints |
| `docs/ARCHITECTURE.md` | Technical architecture and system design |
| `docs/IMPLEMENTATION_PLAN.md` | Implementation phases, tasks, and dependencies |
| `docs/OPEN_QUESTIONS.md` | Unresolved decisions and pending clarifications |
| `docs/design/DESIGN_SYSTEM.md` / `SAAS_UI_POLICY.md` / `WIREFRAME_GUIDE.md` | UX specification: tokens, SaaS page patterns, and the hi-fi prototype inventory in `docs/design/pages/`. The prototype is a specification only — not implemented code and not imported by `client/` |
| `docs/design/design-suggestion.md` | Non-binding design suggestions (missing screens, redundant content, plain-language/SaaS alignment). Suggestions only — applying one requires a decision recorded there or in `OPEN_QUESTIONS.md`; never silently redesign prototype pages |
| Original SRS | Original client requirements and reference material |
| Source code | Current implemented behavior |

Important rules:

- Read relevant documentation before implementing features.
- Do not silently invent missing business requirements.
- If documentation conflicts, identify the conflict instead of arbitrarily choosing one interpretation.
- Treat explicitly approved decisions as authoritative.
- Do not modify the original SRS unless explicitly requested.
- Keep project documentation synchronized with approved decisions and implementation changes.
- If an implementation conflicts with an approved requirement, identify and resolve the conflict rather than changing the requirement silently.

## 4. Product Scope Discipline

The current product is a candidate discovery platform, not a complete recruitment management system.

Current core functionality includes:

- Employee registration and profiles.
- CV uploads with ML-assisted extraction, category suggestion, employee correction, and final confirmation.
- Administrator-configured categories, subcategories, skills, and profile prices.
- Direct employer registration.
- Candidate discovery and filtering with privacy-safe previews.
- Cart checkout and Razorpay payments.
- Purchase entitlements controlling access to protected profiles and CVs.
- CV downloads with exact version logging.
- Administrative management.
- Permission-group-based Subadmin access.
- Support tickets for refunds, cancellations, and other issues.
- Audit logging.

Do not independently introduce features such as:

- Job listings.
- Job applications.
- Applicant tracking systems.
- Interview scheduling.
- Recruitment pipelines.
- Alternative payment gateways, manual payment verification, QR payments, or payment-proof review.
- AI-based candidate ranking or scoring.
- Autonomous ML decisions that bypass employee review and confirmation.
- General-purpose career advice.

These require explicit product approval. The ML-assisted CV extraction and categorisation workflow described above is approved. The pre-trained model choice and self-hosted approach are recorded in `docs/OPEN_QUESTIONS.md`; remaining confidence and override details remain tracked there.

## 5. Technology and Architecture Discipline

The repository currently contains a React and Django scaffold.

This is the starting point, not a finalized technology-stack decision.

Before making major technical decisions:

1. Inspect the existing repository.
2. Understand the current implementation.
3. Review architecture documentation.
4. Identify existing dependencies and constraints.
5. Evaluate alternatives where necessary.
6. Explain significant trade-offs.
7. Obtain approval for consequential changes.

General architecture principles:

- Prefer a modular, maintainable architecture.
- Avoid unnecessary microservices.
- Avoid introducing infrastructure without a concrete requirement.
- Keep business logic separate from presentation logic.
- Keep authorization and validation in the backend.
- Use clear module boundaries.
- Avoid duplicated business logic.
- Design for transactional consistency.
- Prefer established, well-maintained libraries over unnecessary custom implementations.

Do not introduce architectural complexity merely to make the project appear enterprise-grade.

## 6. Repository Exploration and Graphify

Before implementing a feature, inspect the relevant parts of the repository.

Understand:

- Existing directory structure.
- Application entry points.
- Existing modules and services.
- Data models and relationships.
- API endpoints.
- Authentication and authorization.
- Configuration and environment variables.
- Existing tests.
- Existing documentation.

Graphify has already been run in the project directory.

Use its output when it helps understand code relationships, dependencies, and implementation impact.

Do not assume Graphify's output is always current. If the repository changes significantly, regenerate or refresh the graph using the installed tooling and its documented workflow.

Do not waste time repeatedly exploring unrelated files.

## 7. Skill and Tool Usage

The project uses installed OpenCode skills, including skills from the Farmage OpenCode skills collection.

Rules:

- Inspect available skills when they are relevant to a task.
- Read the skill instructions before using a skill.
- Follow the skill's documented workflow.
- Use specialized skills when they materially improve the result.
- Avoid loading unrelated skills.
- Avoid invoking multiple skills that perform substantially the same work.
- Do not assume a skill's availability or capabilities without checking.

Skills are tools for improving implementation quality. They do not override project requirements or explicit user decisions.

## 8. Agent Delegation

The primary agent owns the final result.

Delegate work selectively when it provides a clear benefit.

Suitable delegation examples:

- Independent codebase analysis.
- Security review.
- Test-case generation.
- Documentation review.
- Research into a specific technical problem.
- Independent review of a completed implementation.

Delegation rules:

- Give subagents precise tasks and relevant context.
- Avoid assigning overlapping tasks without a reason.
- Avoid excessive agent creation.
- Do not assume delegated work is correct.
- Review important findings and code changes.
- Resolve conflicting recommendations independently.
- The primary agent remains responsible for integration, testing, and final quality.

Do not delegate trivial tasks that are faster and safer to complete directly.

## 9. Development Workflow

For non-trivial tasks, follow this workflow.

### Step 1: Understand

- Read relevant documentation.
- Inspect the affected code.
- Understand the expected behavior.
- Identify dependencies and edge cases.
- Identify missing business decisions.

### Step 2: Plan

- Break the task into logical steps.
- Identify affected modules and files.
- Identify data-model and API changes.
- Identify authorization requirements.
- Identify tests required.

For small, low-risk tasks, a lightweight plan is sufficient.

### Step 3: Implement

- Follow existing project conventions where appropriate.
- Write maintainable code.
- Keep changes focused.
- Avoid unrelated refactoring.
- Handle errors explicitly.
- Validate inputs on the backend.
- Maintain consistent API behavior.

### Step 4: Verify

- Run relevant tests.
- Run linting and formatting checks where configured.
- Run type checks where applicable.
- Verify important workflows.
- Test failure and boundary conditions.
- Check for authorization bypasses.
- Check for data consistency issues.

Do not claim that a test passed unless it was actually executed successfully.

### Step 5: Review

Review the implementation for:

- Correctness.
- Security.
- Authorization.
- Data integrity.
- Error handling.
- Performance.
- Maintainability.
- Unintended scope changes.

### Step 6: Report

Summarize:

- What changed.
- Which files were affected.
- Important implementation decisions.
- Tests and checks executed.
- Known limitations.
- Remaining work.

Be explicit about failures and incomplete verification.

## 10. Security Requirements

Security is a core requirement, especially because the platform stores personal information and candidate CVs.

### 10.1 Authentication

- Store passwords securely using established password-hashing mechanisms.
- Never store plaintext passwords.
- Protect authentication endpoints.
- Implement secure session or token handling according to the approved architecture.
- Validate authentication state on protected backend endpoints.

### 10.2 Authorization

- Never rely exclusively on frontend route guards or hidden UI elements.
- Enforce access control in backend services and APIs.
- Validate ownership of employer and employee resources.
- Enforce role-based access.
- Enforce permission-group-based access for Subadmins.
- Deny access by default when permissions are missing or ambiguous.

### 10.3 Candidate Privacy

- Candidate CVs and protected contact information must not be publicly accessible.
- Employers must not access protected information before a verified successful purchase entitlement exists.
- Backend endpoints must enforce purchase ownership and access rights on every request.
- File storage must not expose private files through predictable public URLs.
- Downloads must validate authorization before serving files.
- Do not leak protected information through search responses, logs, error messages, or API metadata.

### 10.4 Payment Security

- All payments are made through Razorpay. No alternative payment path may grant access.
- The backend creates Razorpay orders using server-resolved amounts in integer paise.
- Checkout responses must be verified with Razorpay's signature verification helper.
- Webhook signatures must be verified against the raw request body.
- Payment handling must be idempotent; duplicate callbacks or webhook events must not create duplicate payments or entitlements.
- Client-reported success is never sufficient to grant access.
- Razorpay secret keys and webhook secrets must remain server-side.
- Payment-related actions must be auditable.

### 10.5 ML and Resume Data Handling

- Resume/CV content may be processed by the approved ML model only for approved extraction and categorisation purposes.
- Do not use candidate CV/resume content to train or fine-tune models without explicit approval.
- Model outputs are suggestions only: extracted fields and category must be shown to the employee for review and correction.
- The employee's final confirmation is required before profile data and price-relevant category become effective.
- Record the model/version and confidence metadata needed to explain the suggestion; never log full CV contents.
- The selected pre-trained model and self-hosted approach are recorded in OQ-025; confidence thresholds and detailed override/audit UX remain open in OQ-028.
- Resume-data retention remains tracked in OQ-013; training or fine-tuning on CV content requires explicit approval.

### 10.6 File Security

- Validate file types and sizes on the backend.
- Do not trust file extensions alone.
- Store uploads securely.
- Prevent path traversal and unsafe file handling.
- Avoid executing uploaded files.
- Restrict access to CVs, ticket attachments, and other private uploads.

### 10.7 Secrets and Configuration

- Never commit credentials, API keys, passwords, or private secrets.
- Use environment variables or an approved secrets-management mechanism.
- Provide example environment files without real credentials.
- Validate required configuration at startup.

## 11. Financial and Data Integrity

Orders, payments, profile prices, and purchase entitlements are financially significant operations.

Treat them as transactional business operations, not ordinary CRUD updates.

Rules:

- Maintain auditable order, payment, purchase, and refund records.
- Do not rely only on a mutable status field as the financial history.
- Use database transactions for operations involving multiple related financial changes.
- Prevent duplicate order creation with idempotency keys.
- Prevent duplicate payment fulfillment from Checkout callbacks or webhook replays.
- Do not grant access when payment verification fails or the amount/order does not match.
- Snapshot the applicable profile price and category in each order item; later price changes must not alter completed orders.
- Record relevant actor, timestamp, source, and Razorpay reference information.
- Do not silently alter historical financial records.
- Use appropriate database constraints and idempotency controls.
- Represent money as integer paise with `INR` currency; never use floating point for amounts.

## 12. Configurable Business Rules and Platform Settings

The following values must be configurable through the administrative system or approved environment/secret configuration and must never be hardcoded into application logic:

- Categories, subcategories, and skills.
- Profile prices by category/subcategory, including effective dates and active/inactive state.
- Razorpay mode and non-secret operational references; keys and webhook secrets must remain server-side secrets.
- One-time purchase/lifetime profile access (OBR-021): no expiry or repurchase flow.
- Razorpay fee/GST treatment (OBR-023): platform-side settlement costs only, not buyer-facing line items.
- Selected pre-trained model/version configuration and confidence rules once OQ-028 is resolved.
- Upload size limits, allowed file formats, support email, and other approved platform settings.

### Administrative authority

- Superadmin has full configuration authority.
- Subadmin may manage these settings only when explicitly granted the relevant permissions through the permission-group system.
- Do not assume every Subadmin can modify every setting.
- Keep separate permissions for distinct configuration responsibilities.

### Implementation requirements

- Store configurable settings in persistent application data.
- Do not use frontend constants or source-code values as the authoritative configuration.
- Backend business logic must read the applicable configuration.
- Validate all configuration changes.
- Enforce authorization on the backend.
- Record configuration changes in audit logs.
- Preserve historical orders, payments, purchases, price snapshots, and audit records.
- Changes to category, subcategory, or profile prices must not silently alter completed orders or purchased access.
- Use the applicable profile price at cart/checkout time and preserve that historical context in order items and entitlements.

## 13. Database and Data Model Discipline

- Design clear relationships between entities.
- Use appropriate foreign keys and database constraints.
- Avoid unnecessary duplication.
- Use migrations for schema changes.
- Do not modify production data through ad hoc scripts without approval.
- Avoid destructive migrations unless explicitly approved.
- Preserve historical financial and administrative records.
- Use appropriate indexing for frequently searched fields.
- Consider transaction boundaries when designing services.
- Ensure data ownership and authorization rules are represented correctly.

## 14. Dependencies and Infrastructure

- Avoid unnecessary dependencies.
- Prefer stable, maintained packages.
- Review licensing and security implications when introducing dependencies.
- Do not add infrastructure without a clear requirement.
- Do not introduce paid services without approval.
- Keep local development reproducible.
- Document required environment variables and setup steps.
- Keep secrets out of version control.

## 15. Git and Destructive Operations

- Do not overwrite unrelated user changes.
- Inspect repository status before significant modifications.
- Avoid destructive commands.
- Do not delete files simply because they appear unused without investigating references.
- Do not rewrite Git history or force-push without explicit approval.
- Do not commit, push, publish, or deploy unless requested or explicitly authorized.
- Keep changes focused and reviewable.

## 16. Documentation Maintenance

Documentation is part of the implementation.

Update the relevant documentation when:

- A business workflow changes.
- A data model changes.
- An API contract changes.
- A module boundary changes.
- An architectural decision is finalized.
- A new environment variable or dependency is introduced.
- A feature's behavior changes.
- A previously open question is resolved.

Keep the following documents synchronized:

- `docs/PROJECT.md`
- `docs/BUSINESS_RULES.md`
- `docs/ARCHITECTURE.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/OPEN_QUESTIONS.md`

Do not duplicate large sections unnecessarily. Link related documents where appropriate.

## 17. Definition of Done

A task is not complete merely because code has been written.

A task is complete when:

- The requested behavior is implemented.
- Relevant edge cases are handled.
- Backend authorization is enforced.
- Data integrity is maintained.
- Relevant tests have been executed.
- No known critical regression remains.
- Relevant documentation is updated.
- Unresolved issues are clearly reported.

If verification cannot be completed, state exactly what remains unverified.

## 18. Core Engineering Principle

Build Twodots as a secure, maintainable, production-conscious product without overengineering it.

Prefer correct business behavior, strong data integrity, clear authorization, and understandable code over unnecessary abstractions or premature scalability work.

The primary agent owns the quality of the final implementation.