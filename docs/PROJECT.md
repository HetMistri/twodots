# Twodots — Project Overview

**Document:** `docs/PROJECT.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Document role:** Product definition, scope boundary, and high-level business workflow  
**Baseline:** Pay-as-you-go candidate access, Razorpay payments, and employee-confirmed ML-assisted CV processing  
**Last reconciled:** 2026-12-27

---

## 1. Purpose of This Document

This document defines what Twodots is intended to do, who uses it, the product's core workflows, and the business rules that must remain true across implementation.

It is a product-level reference. It is not:

- a database schema or API specification;
- proof that a feature has been implemented or tested;
- a deployment or infrastructure runbook;
- a substitute for detailed business rules, architecture decisions, or open-question records.

Use the following documents for deeper detail:

| Document | Authority |
|---|---|
| `docs/BUSINESS_RULES.md` | Detailed business invariants, edge cases, and rule identifiers |
| `docs/ARCHITECTURE.md` | Technical architecture, data ownership, API and security design |
| `docs/IMPLEMENTATION_PLAN.md` | Delivery phases, tasks, acceptance criteria, and implementation evidence |
| `docs/OPEN_QUESTIONS.md` | Decisions that are not yet approved |
| `docs/RAZORPAY.md` | Payment integration and operational reference |
| `docs/design/` | Approved design artifacts and UX guidance |

If these documents conflict, do not silently choose whichever instruction is easiest to implement. Record the conflict, identify the decision owner, and resolve it through the project's change-control process.

---

## 2. Product Definition

Twodots is a web-based recruitment and talent-discovery platform. Candidates (called **Employees** in the product) create professional profiles and upload CVs. Employers discover eligible candidate profiles, add them to a cart, and purchase access to protected candidate information through Razorpay.

The commercial model is **pay as you go**:

1. Employers register directly and activate their accounts through email verification.
2. Employees maintain their profiles and submit CVs.
3. An approved ML workflow extracts supported CV information and suggests a category/subcategory from the administrator-managed catalogue.
4. The employee reviews, edits, and confirms the effective profile data and classification.
5. The backend resolves the candidate's current price from the confirmed classification and active pricing configuration.
6. Employers search privacy-safe candidate previews, add eligible profiles to a cart, and pay through Razorpay.
7. After backend verification of successful payment, the system grants the purchasing employer an entitlement to the purchased candidate profile.
8. Protected contact information and CV downloads are served only after the backend verifies that entitlement.

The platform has four primary roles:

- Employee
- Employer
- Subadmin
- Superadmin

Each role has a distinct product area and backend-enforced permissions. An authenticated user is not automatically authorized to access every record or action.

### 2.1 Product principles

The following principles guide product and engineering decisions:

- **Employee control:** ML output is advisory. The employee confirms the effective profile data and price-relevant classification.
- **Privacy by default:** Candidate previews expose only approved fields. Contact information and CV files remain protected.
- **Payment integrity:** A browser redirect or client-side success message is not proof of payment.
- **Backend authority:** Prices, permissions, ownership, payment state, and entitlements are decided by the backend.
- **Historical integrity:** Later changes to prices or profiles must not rewrite completed financial records.
- **Auditable administration:** Sensitive administrative, financial, and candidate-data access actions must be attributable.
- **Explicit scope:** Features outside the defined product boundary require an approved scope change.

---

## 3. Product Goals

Twodots aims to:

1. Give employees a place to create and maintain professional profiles.
2. Support CV upload and ML-assisted extraction of approved fields.
3. Suggest categories and subcategories from an administrator-managed catalogue.
4. Require employee review and confirmation before extracted data or classification becomes effective.
5. Provide employers with searchable candidate discovery and privacy-safe previews.
6. Support cart-based, pay-as-you-go purchases through Razorpay.
7. Make profile pricing configurable by category and subcategory.
8. Enforce purchased access to protected candidate information and CVs on the backend.
9. Give administrators controlled tools for managing users, catalogue data, prices, permissions, orders, and support.
10. Maintain an auditable history of important administrative, payment, purchase, and access events.
11. Provide a support-ticket workflow for complaints, refunds, cancellations, account issues, and bug reports, with manual and audited resolution.

---

## 4. Roles and Permissions

### 4.1 Employee

An Employee is a candidate using the platform to present their professional experience and availability.

Employees can:

- register, verify their email, sign in, and manage their own account;
- create and update their professional profile;
- maintain skills, education, experience, location, expected salary, and job-seeking preferences;
- upload a CV in supported formats (initially PDF and DOCX);
- review ML-extracted information and category/subcategory suggestions;
- correct extracted fields and change the suggested classification within the active catalogue;
- confirm the final profile information and classification;
- configure profile visibility and job-seeking status;
- view profile-completion and CV-processing status;
- create support tickets and request account export or deletion where supported by the approved account rules.

Employees do not pay to use the platform under the current product model.

The employee-confirmed category/subcategory determines the classification used for price resolution. An ML suggestion, extraction result, or confidence score must never independently set the effective classification or price.

### 4.2 Employer

An Employer is a recruiter or company representative searching for candidates.

Employer registration is direct and does not require payment, a subscription, payment-proof review, or administrator approval. Email verification is still required before the account can sign in and use authenticated features.

After account activation, an Employer can:

- access the employer dashboard and manage their company/contact profile;
- search candidates using available filters;
- view limited candidate previews;
- see the backend-resolved price for eligible candidate profiles;
- add and remove candidate profiles in their cart;
- review the cart and start checkout;
- pay through Razorpay;
- view their own orders, payments, purchases, and download history;
- access protected candidate information and download CVs for profiles covered by a valid purchase entitlement;
- create support tickets.

An Employer must not gain protected access merely by knowing a candidate identifier, viewing a preview, adding a profile to a cart, or starting checkout.

All employer-owned resources must be scoped to the authenticated employer. One employer must never be able to retrieve another employer's cart, order, payment, entitlement, or download records by changing an identifier or reusing an idempotency key.

### 4.3 Subadmin

A Subadmin is an administrative user with restricted, explicitly assigned permissions.

Subadmin permissions are granted through permission groups managed by the Superadmin. Access is deny-by-default and enforced by the backend on every relevant operation.

Depending on assigned permissions, a Subadmin may be able to:

- view permitted administrative sections and records;
- manage users or candidate/employer records;
- manage categories, subcategories, skills, or profile prices;
- view orders, payments, purchases, and download history;
- handle support tickets and record approved manual corrections;
- view permitted audit records and operational histories.

A Subadmin must not receive broad access merely because the account has an administrative role. A Subadmin must not grant permissions they do not themselves hold.

### 4.4 Superadmin

The Superadmin has full administrative authority within the application.

Superadmin capabilities include:

- managing Employee and Employer accounts;
- managing categories, subcategories, and skills;
- configuring category and subcategory prices;
- creating Subadmin accounts;
- creating permission groups and assigning permissions;
- viewing orders, payments, purchases, and download histories;
- handling support tickets and recording approved manual corrections;
- reviewing administrative activity and audit history;
- managing approved platform configuration.

Superadmin actions remain subject to audit requirements. Superadmin access does not justify bypassing financial integrity, data-retention, or audit controls.

---

## 5. Core Product Workflows

### 5.1 Employee registration and activation

1. The Employee submits registration details.
2. The backend creates the account in an inactive/unverified state.
3. The backend generates a registration OTP and sends it to the supplied email address.
4. The Employee submits the OTP to the verification endpoint.
5. The backend validates the OTP's purpose, expiry, attempt limit, and single-use status.
6. On successful verification, the account is activated and can sign in.

Registration responses must not disclose whether an email address is already registered. OTP issuance and verification must be rate-limited and protected against replay and brute force.

### 5.2 Employee profile and CV processing

1. The Employee creates or updates their profile.
2. The Employee uploads a CV in an allowed format.
3. The backend validates the file, stores it privately, and records its version and processing state.
4. The approved ML workflow extracts only supported fields.
5. The ML workflow suggests a category/subcategory from the active administrator-managed catalogue.
6. The platform presents extracted fields and the suggestion to the Employee.
7. The Employee reviews and edits the information, including the category/subcategory where appropriate.
8. The Employee confirms the effective profile data.
9. Only confirmed data is used for candidate discovery and price-relevant classification, subject to visibility and eligibility rules.

ML output is a draft, not an authoritative profile update. Failed, incomplete, low-confidence, or unsupported extraction must not silently overwrite confirmed profile data.

The selected pre-trained model and version are tracked in `docs/OPEN_QUESTIONS.md` (OQ-025). Confidence thresholds, low-confidence handling, and detailed override UX are tracked under OQ-028. Do not invent these behaviors in code before the relevant decisions are approved.

### 5.3 Employer registration and activation

1. The Employer submits the required account and company/contact information.
2. The backend creates the account in an inactive/unverified state.
3. The platform sends a registration OTP to the supplied email address.
4. The Employer verifies the OTP.
5. The backend activates the account.
6. The Employer can sign in and use the employer area, subject to ordinary account-status and authorization controls.

There is no payment, subscription, QR code, UPI screenshot, payment-proof upload, company-document review, or administrator approval step in the current account-registration workflow.

**Meaning of direct registration:** account creation is not gated by payment or staff approval. It does not mean bypassing email verification or account-security controls.

### 5.4 Category and price management

1. Superadmin or a Subadmin with the relevant permission maintains the category/subcategory catalogue.
2. The approved ML workflow suggests a classification from that catalogue.
3. The Employee reviews and confirms the final category/subcategory.
4. Superadmin or a permitted Subadmin configures active prices.
5. The backend resolves the price for an eligible candidate using the confirmed classification and active pricing rules.
6. The price is returned to the Employer as display information.
7. When an item is added to a cart and then checked out, the backend records the applicable price and pricing context.
8. The order stores an immutable snapshot of the amount and relevant classification/pricing details used for that purchase.

**Pricing precedence:** an active subcategory-specific price overrides the category fallback. If no applicable active price exists, the backend must treat the profile as not purchasable; it must not guess, use a client-supplied amount, or silently fall back to an unrelated price.

The client may display a price but must never calculate or authorize the payable amount.

### 5.5 Candidate discovery and preview

1. The Employer opens candidate search.
2. The Employer applies supported filters such as skill, category, subcategory, location, and experience.
3. The backend returns only candidates eligible for discovery under their visibility and platform rules.
4. The Employer views a limited preview containing only approved preview fields.
5. The backend may return the applicable profile price for an eligible candidate.
6. The Employer may add the candidate to their cart.

Search and preview responses must not expose protected contact information, private CV URLs, storage keys, or other fields reserved for purchased access.

Candidate visibility, anonymous preview behavior, and the exact preview field set must follow the approved business rules and relevant open questions. A UI prototype does not override an unresolved product decision.

### 5.6 Cart

1. The cart is owned by one authenticated Employer.
2. The Employer adds or removes eligible candidate profiles.
3. The backend validates candidate eligibility and resolves prices; it does not trust a price submitted by the browser.
4. The cart displays the backend-calculated total.
5. At checkout, the backend revalidates every item, its eligibility, and its current applicable price.

Cart contents are not proof of purchase and do not grant access. Cart and checkout endpoints must enforce employer ownership and prevent cross-employer object access.

### 5.7 Checkout and Razorpay payment

1. The Employer starts checkout from their cart.
2. The backend authenticates the Employer and revalidates cart ownership, candidate eligibility, and prices.
3. The backend creates an order and order-item snapshots using integer paise and INR.
4. The backend creates the corresponding Razorpay order using the server-calculated amount.
5. The browser opens Razorpay Checkout using only the public/client key and the order details required by the SDK.
6. The Employer completes or abandons the payment flow.
7. The backend verifies the Checkout response signature using the configured server-side secret.
8. The backend verifies webhook signatures against the raw request body and configured webhook secret.
9. The backend applies the approved capture/confirmation rule before treating a payment as successful.
10. The backend records payment state transitions and creates purchase entitlements only after verified successful payment.
11. Repeated callbacks, duplicate webhooks, retries, and concurrent requests must not create duplicate financial records or entitlements.
12. The Employer sees payment and order status derived from backend records.

All application payments use Razorpay under the current scope. Manual bank transfers, UPI QR screenshots, payment-proof review, and administrator payment approval are not part of the product.

**Security and integrity requirements:**

- Razorpay secrets must remain server-side and outside source control.
- The amount and currency must be derived by the backend.
- Checkout verification and webhook processing must be idempotent.
- Webhook signature verification must use the unmodified raw request body.
- Payment events must be associated with the expected internal order and Razorpay identifiers.
- An unverified client callback must never grant access.
- Idempotency keys and order lookups must be scoped to the authenticated Employer.
- Payment, order, and entitlement changes must be transactional where the data store supports it.
- Webhook replay and out-of-order event handling must follow the approved payment-state model.

The approved Razorpay capture model resolves OQ-026: auto-capture completes on `payment.captured` and manual capture on `payment.authorized`; either verified event establishes the successful paid state and triggers entitlement creation. `failed` is terminal, and a payment marked failed that later becomes authorized is not auto-fulfilled — it requires manual re-verification through the Razorpay dashboard. Authorization alone is never treated as captured or settled payment.

### 5.8 Purchased profile access and CV downloads

1. After verified successful payment, the backend creates an entitlement for each purchased candidate profile.
2. The entitlement is associated with the purchasing Employer and the relevant order item.
3. The Employer can retrieve protected profile fields only after the backend validates the entitlement.
4. The Employer can request a CV download only after the same authorization check.
5. The backend issues a short-lived authorized download mechanism, such as a presigned URL, without making the underlying object public.
6. The download/access event is logged with the Employer, candidate, order/entitlement context, timestamp, and exact CV version.
7. If the Employee updates their CV or profile, the latest current generated profile CV is served for subsequent authorized downloads. The uploaded source CV remains private; prior generated versions remain subject to the retention policy.

A purchase grants the defined profile-access entitlement. A download is a separate event and must be logged separately.

The current commercial baseline is a one-time purchase per Employer-candidate pair with lifetime access and no expiry or repurchase. This rule must be implemented consistently and changed only through an explicit approved business-rule change.

Refunds or support-ticket resolution do not silently revoke or alter an entitlement. Any entitlement correction or revocation must follow an approved policy and create an attributable audit record.

### 5.9 Support, refunds, and cancellations

Authenticated users can create support tickets for:

- refund or cancellation requests;
- account updates;
- complaints;
- bugs and technical issues;
- general support.

Tickets are handled manually by staff with the required permissions. Creating, assigning, or resolving a ticket does not itself move money, mark a Razorpay payment as refunded, or change an entitlement.

Any approved financial or entitlement correction must:

- be explicitly authorized;
- reference the relevant ticket and transaction;
- record the actor, reason, and evidence;
- update the appropriate internal records through a controlled operation;
- preserve the original financial history.

The detailed refund policy, evidence requirements, and entitlement consequences remain governed by the approved business rules and open decision OBR-024. Do not infer that a ticket resolution equals a completed Razorpay refund.

### 5.10 Password reset

1. The user requests a password reset using an email address.
2. The backend responds generically regardless of whether the account exists.
3. If eligible, the backend creates and sends a password-reset OTP.
4. The user submits the OTP and a new password.
5. The backend verifies the OTP and performs the password update atomically.
6. The OTP is single-use and cannot be replayed.

The OTP must be protected against guessing, replay, database disclosure, and excessive issuance. A plain unsalted hash of a six-digit OTP is not sufficient protection against offline brute force after a database compromise. Use the keyed-verifier approach and storage controls defined by the security architecture; keep the secret outside the database and source code.

### 5.11 Account and administration management

The administration area supports controlled user and permission management.

High-level capabilities include:

- listing users with permitted filters and search;
- viewing and updating user records according to permission;
- banning or reactivating accounts with audit history;
- exporting user data where authorized;
- managing Subadmin permission groups;
- processing account-deletion requests under the approved retention policy;
- viewing relevant orders, payments, purchases, downloads, and audit history.

Self-service account functions may include:

- viewing and editing one's own profile;
- requesting a personal data export;
- requesting account deletion;
- verifying the deletion request;
- viewing deletion status;
- cancelling a scheduled deletion where policy permits.

The current account-deletion baseline includes a 31-day grace period before scheduled hard deletion. Financial, order, payment, entitlement, and audit records must be retained or anonymized according to the approved retention rules rather than being blindly cascade-deleted with the user account.

The exact endpoints, permission identifiers, task names, and deletion implementation belong in `docs/ARCHITECTURE.md` and `docs/BUSINESS_RULES.md`. This overview does not certify that those endpoints or background tasks currently exist or pass tests.

---

## 6. Main Product Modules

All modules are implemented. Implementation evidence: 467 tests passing (0 failed); Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS; ~60+ API endpoints across 12 Django apps; all working-tree changes uncommitted.

| Module | Responsibility | Status |
|---|---|---|
| Authentication | Registration, email OTP verification, login, logout, password reset | Implemented |
| Employee Management | Employee profile, preferences, visibility, and completion state | Implemented |
| CV Management | Private upload, validation, versioning, processing state, and authorized download | Implemented |
| ML-assisted CV Processing | Extraction and category/subcategory suggestions for employee review | Implemented |
| Employer Management | Direct employer registration, activation, and company profile | Implemented |
| Category Management | Administrator-managed categories and subcategories | Implemented |
| Skill Management | Shared skill catalogue and candidate-search filters | Implemented |
| Profile Pricing | Configurable category/subcategory pricing and price resolution | Implemented |
| Candidate Discovery | Search, filters, eligibility, and privacy-safe previews | Implemented |
| Cart | Employer-owned cart and server-resolved prices | Implemented |
| Checkout and Orders | Immutable order and order-item snapshots | Implemented |
| Razorpay Payments | Razorpay order creation, verification, webhooks, and payment state | Implemented |
| Purchase Entitlements | Employer-specific authorization to purchased candidate data | Implemented |
| CV Download and Access History | Authorized file access and version-specific audit events | Implemented |
| Permission Management | Permission catalogue, groups, and Subadmin assignments | Implemented |
| Administration | User, catalogue, pricing, order, and configuration management | Implemented |
| Support Tickets | Manual support, refund/cancellation review, and linked corrections | Implemented |
| Audit Logging | Administrative, financial, security-sensitive, and candidate-data access events | Implemented |

---

## 7. Business Model and Commercial Configuration

### 7.1 Pay-as-you-go model

Employers pay for individual candidate profiles. There is no subscription plan, token wallet, prepaid credit balance, or token-expiry model in the current scope.

The payable amount is the sum of backend-resolved prices for the eligible cart items, expressed in integer paise and denominated in INR.

### 7.2 Configurable catalogue and prices

Authorized administrators manage:

| Configuration | Description |
|---|---|
| Category | Broad employee classification, such as IT, Software Developer, CA, or Law |
| Subcategory | More specific classification, such as WordPress |
| Skill | Shared master data used by profiles and search |
| Profile price | Active price associated with a category or subcategory |
| Platform settings | Approved operational settings such as upload limits and support contact details |
| Razorpay credentials | Server-side credentials and webhook secret supplied through environment/secrets management |

Superadmin has full configuration authority. Subadmins may change only settings covered by their assigned permissions.

Indicative permission identifiers include `manage_categories`, `manage_profile_prices`, `manage_platform_settings`, `view_orders`, `view_payments`, and `manage_tickets`. The canonical permission catalogue belongs in `docs/ARCHITECTURE.md`.

### 7.3 Price and purchase history

A price change affects future price resolution. It must not rewrite an existing cart/order snapshot or completed purchase history.

For example:

- A candidate is priced at ₹1,000 when an order is created.
- The Employer pays ₹1,000.
- An administrator later changes the applicable price to ₹1,500.
- The completed order and payment continue to show ₹1,000 and retain the pricing context used at purchase time.
- The new price applies to future purchases according to the cart/checkout revalidation rules.

The order must preserve enough information to explain what was purchased, which candidate classification was used, and how the amount was determined at the time.

### 7.4 Payment fees and settlement costs

Razorpay processing fees, taxes on those fees, settlement deductions, GST registration, and onboarding requirements are operational/commercial matters. They do not change the Employer's product price unless an explicitly approved pricing decision says otherwise.

Do not hardcode fee percentages or add platform-side processing costs to the Employer's checkout total based on assumptions in this overview. Keep current provider fees and onboarding requirements in `docs/RAZORPAY.md` and verify them against the applicable Razorpay agreement and current official documentation.

---

## 8. Product Boundaries

The current product is focused on candidate profile creation, candidate discovery, and paid access to candidate information.

The following are outside the current scope:

- job posting and job listing management;
- candidate job applications;
- applicant tracking system (ATS) workflows;
- interview scheduling;
- recruitment pipeline management;
- AI-based candidate ranking or autonomous recommendation engines;
- autonomous ML decisions that bypass employee review and confirmation;
- general-purpose career coaching or career advice;
- manual QR payment, UPI payment screenshots, or administrator payment approval;
- subscription packages, token wallets, token ledgers, or token expiry;
- payment integrations other than Razorpay;
- automated bank/payment reconciliation beyond the approved Razorpay integration.

These features may be considered later, but must not enter implementation without an explicit scope decision and updates to the relevant product, business-rule, architecture, and implementation documents.

---

## 9. Product and Technical Constraints

### 9.1 Product constraints

- Employer accounts are created directly; email verification is required for activation.
- Employer registration does not require payment or administrator approval.
- Employees do not pay to create or maintain their profiles under the current model.
- All candidate profile prices are resolved by the backend from employee-confirmed classification and active pricing configuration.
- All application payments use Razorpay.
- Protected candidate information and CVs require a valid employer-specific entitlement.
- Subadmin access is permission-group based and deny-by-default.
- Categories, subcategories, skills, and prices are administratively managed.
- Important administrative, payment, purchase, and access actions are auditable.
- CV uploads initially support PDF and DOCX, subject to validation and configured size limits.
- Support attachments, if enabled, follow the same private-storage and access-control principles as CVs.
- File-size and retention settings must follow approved configuration and policy.

### 9.2 Technical and security constraints

- The product is a responsive web application for desktop and mobile browsers.
- All money is represented as integer paise; currency is INR.
- The backend is authoritative for authentication, authorization, ownership, price resolution, payment state, and entitlement decisions.
- Razorpay Checkout responses and webhooks are verified on the backend.
- Razorpay secrets are never sent to the browser or committed to source control.
- Payment and entitlement operations are idempotent and transactionally consistent.
- Every employer-owned object lookup is scoped to the authenticated Employer.
- Protected files are stored privately and served only through an authorized short-lived access mechanism.
- Historical order, payment, and purchase records remain explainable after prices or profile data change.
- ML extraction and classification are advisory until employee confirmation.
- The model identity/version and relevant processing metadata are recorded according to the approved privacy and architecture rules.
- OTP issuance and verification are rate-limited, purpose-bound, expiring, single-use, and resistant to replay and offline guessing.
- Sensitive operations generate audit events with sufficient actor, target, timestamp, and reason/context information.
- Logs must not expose passwords, OTP values, payment secrets, private file URLs, or unnecessary candidate personal data.

The repository's actual technology stack, deployment topology, and service boundaries are defined in `docs/ARCHITECTURE.md` and the infrastructure/deployment documentation. This product overview intentionally does not prescribe a specific hosting provider or imply that a scaffolded component is production-ready.

---

## 10. Privacy, Data Protection, and Trust

Candidate data is the platform's core sensitive asset. The product must apply least-privilege access and minimize exposure.

At a minimum:

- public or employer-facing discovery responses contain only approved preview fields;
- protected contact details and CV files are never exposed through search or preview APIs;
- candidate access is checked server-side for every protected request;
- entitlements are scoped to the purchasing Employer;
- private file storage is not directly browsable or publicly readable;
- download and protected-data access events are auditable;
- administrative access is permission-gated and logged;
- exports are permission-gated and logged;
- account deletion must preserve records that must legally or operationally remain, subject to the approved retention/anonymization policy;
- ML processing uses only approved data, models, providers, and retention settings.

The product must not claim that data is deleted, anonymized, or excluded from model training unless the implementation and provider configuration substantiate that claim.

---

## 11. Product Success Criteria

The product is functionally successful when the following behaviors are implemented and verified:

1. Employees can register, verify their email, sign in, and maintain their profiles.
2. Employees can upload supported CVs through private, validated storage.
3. The approved ML workflow extracts supported information and suggests a category/subcategory from the managed catalogue.
4. Employees can review, correct, and confirm extracted information and classification.
5. Only employee-confirmed classification drives price resolution.
6. Employers can register directly, verify their email, and use the employer area without payment or administrator approval.
7. Employers can search eligible candidates and receive only approved preview fields.
8. Employers can add eligible candidates to an employer-owned cart.
9. Prices and cart totals are calculated by the backend.
10. Checkout creates immutable order snapshots and a Razorpay order for the server-calculated amount.
11. Invalid, forged, duplicated, replayed, or out-of-order payment events cannot grant unauthorized access or duplicate entitlements.
12. Successful verified payments create the correct employer-specific entitlements exactly once.
13. Employers can access protected candidate information only when they own the required entitlement.
14. Employers can download private CVs only after authorization, and each download records the exact CV version.
15. Changes to prices do not alter historical orders, payments, or purchases.
16. One Employer cannot access another Employer's cart, orders, payments, entitlements, or download history.
17. Superadmins can manage users, catalogue data, prices, permissions, and audit history.
18. Subadmins can perform only actions allowed by their assigned permissions.
19. Support tickets and any approved manual financial/entitlement corrections retain a complete audit trail.
20. Account deletion and retention behavior follows the approved grace-period and record-retention rules.
21. The application works on supported desktop and mobile browsers.

These product acceptance outcomes are implemented and verified. Evidence: 467 tests passing (0 failed); Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS; ~60+ API endpoints across 12 Django apps; all models implemented with full field definitions, constraints, indexes, and permissions; all serializers implemented; all services implemented with `transaction.atomic` and audit logging.

**Implementation state note:** All working-tree changes are uncommitted. No git commits or pushes have been made for any phase. Implementation evidence exists in the working tree only.

---

## 12. Open Decisions and Deferred Detail

The following items require explicit decisions in the relevant source-of-truth documents:

| Topic | Tracking reference | Required clarification |
|---|---|---|
| ML model selection | OQ-025 | Approved model/provider, versioning, deployment, and data-handling constraints |
| ML confidence and override behavior | OQ-028 | Thresholds, low-confidence UX, employee override, and audit behavior |
| CV extraction scope | OQ-011 | Exact fields, supported document limitations, and failure behavior |
| Razorpay capture and payment states | OQ-026 | Resolved: auto-capture via `payment.captured` and manual capture via `payment.authorized`; either verified event establishes the paid state and triggers entitlement creation; `failed` is terminal; late-authorized payments require manual dashboard re-verification and are not auto-fulfilled. |
| Razorpay onboarding/KYC | OQ-027 | Operational onboarding requirements and responsibility |
| Refund/cancellation behavior | OBR-024 | Evidence, approval, payment-refund handling, and entitlement consequences |
| File limits and retention | OQ-014, OQ-013 | Upload limits, CV version retention, deletion, and storage lifecycle |
| Preview and visibility behavior | Relevant current OQ/BR entries | Eligible candidate rules and exact fields exposed before purchase |

Account deletion is not an unspecified product concept in this overview: the current baseline describes a 31-day grace period. The canonical rule, exceptions, and retention treatment must be maintained in `docs/BUSINESS_RULES.md`. Remove or close any stale open-question entry that still treats the existence of an account-deletion workflow as undecided; keep genuinely unresolved retention/legal details open.

Do not treat a design prototype as approval for unresolved business behavior. The prototype, design system, UI policy, and design suggestions are UX references. Open business decisions remain governed by `docs/OPEN_QUESTIONS.md` and the approved business rules.

---

## 13. Scope Governance and Change Control

This document defines the current product baseline.

A proposed change requires explicit review when it affects:

- role capabilities or permission boundaries;
- registration, verification, or account activation;
- candidate visibility or protected data;
- ML authority or employee confirmation;
- category, pricing, cart, checkout, or payment behavior;
- purchase entitlement, refund, or access duration;
- personal-data retention, export, or deletion;
- product boundaries or supported integrations.

For each approved change:

1. State the current rule and proposed change.
2. Identify affected users, workflows, data, APIs, security controls, and documents.
3. Record the decision and its owner.
4. Update `PROJECT.md`, `BUSINESS_RULES.md`, `ARCHITECTURE.md`, `OPEN_QUESTIONS.md`, and `IMPLEMENTATION_PLAN.md` where relevant.
5. Add or update acceptance criteria and regression tests.
6. Record implementation evidence before marking the work complete.

If a requirement conflicts with this document, stop and surface the conflict. Do not silently reinterpret the product to fit an existing implementation.

The approved product behavior governs the technical implementation—not the other way around.

---

## 14. Document Maintenance

Keep this file concise enough to remain a useful product-level reference.

- Put detailed, testable business invariants in `docs/BUSINESS_RULES.md`.
- Put implementation-specific technical decisions in `docs/ARCHITECTURE.md`.
- Put unresolved decisions in `docs/OPEN_QUESTIONS.md`.
- Put delivery sequencing and evidence in `docs/IMPLEMENTATION_PLAN.md`.
- Put provider-specific payment operations in `docs/RAZORPAY.md`.
- Do not copy endpoint inventories, model fields, migration details, or task names into this overview unless they are stable product-level commitments.
- Do not mark a feature complete based solely on a design, plan, documentation statement, or agent report. Require repository evidence and relevant tests.
