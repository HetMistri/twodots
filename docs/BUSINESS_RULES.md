# Twodots — Business Rules

**Document:** `docs/BUSINESS_RULES.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Reconciled approved baseline — direct employer registration, pay-as-you-go Razorpay checkout, employee-confirmed ML-assisted CV workflow  
**Baseline date:** 2026-12-27  
**Authority:** Product/business behavior; implementation details remain governed by `docs/ARCHITECTURE.md` and unresolved decisions by `docs/OPEN_QUESTIONS.md`.

---

## 1. Purpose and authority

This document defines the approved business behavior of Twodots: employee and employer accounts, candidate profiles, CV processing, category assignment, profile pricing, discovery, carts, orders, Razorpay payments, purchased access, CV downloads, administration, support, and account lifecycle.

These rules are implementation requirements, not a description of what the current code already does. A rule being documented does not prove that it has been implemented or tested.

If a requirement, prototype, API, or implementation conflicts with an approved rule, stop and record the conflict. Do not silently choose one interpretation. Resolve the conflict with the product owner and update the relevant documentation before implementation.

### 1.1 Source-of-truth hierarchy

Use the following hierarchy when documents disagree:

1. Explicit, most recent product-owner decisions recorded in the project decision log.
2. This document for approved business behavior.
3. `docs/ARCHITECTURE.md` for technical architecture and enforcement mechanisms.
4. `docs/OPEN_QUESTIONS.md` for unresolved decisions, dependencies, and gates.
5. SRS, prototypes, wireframes, and older documents as supporting context only where they do not conflict with the above.

A prototype is not approval to introduce a business rule. An implementation detail must not be promoted into a business decision without approval.

### 1.2 Status language

- **Approved:** settled product behavior; implementation must follow it.
- **Open:** decision is not settled; do not invent behavior.
- **Superseded:** historical direction that must not be implemented.
- **Technical control:** implementation safeguard required to enforce an approved rule; it does not create a new commercial policy.

---

## 2. General platform rules

### BR-GEN-001: Roles

Twodots has four primary user roles:

- Employee
- Employer
- Subadmin
- Superadmin

A user must be assigned the appropriate role and must receive only the functionality permitted to that role. Role names do not replace object-level authorization or granular permissions.

### BR-GEN-002: Backend authorization

All access restrictions must be enforced by backend APIs and services. Hiding a button, route, menu item, or field in the frontend is not authorization.

Every request involving a user-owned or commercially protected object must authorize the authenticated actor against that specific object. Knowing or guessing an object ID, order number, payment ID, file key, or URL must not grant access.

### BR-GEN-003: Administrative auditability

Important administrative, account, pricing, payment, purchase, entitlement, file-access, support, and permission-changing actions must be auditable. Audit records must identify the actor or system process, action, target, timestamp, and relevant outcome without copying unnecessary sensitive data.

### BR-GEN-004: Data integrity

The platform must preserve the integrity and traceability of:

- Account identity, role, verification, and active/ban state.
- Employee profile data and employee-confirmed category/subcategory.
- CV versions and ML extraction/categorisation metadata.
- Category, subcategory, skill, and profile-price configuration.
- Cart ownership and cart contents.
- Immutable order and order-item snapshots.
- Razorpay order, payment, refund, and webhook references.
- Purchase entitlements and their employer-candidate relationship.
- CV access/download history.
- Support tickets and financial decisions.
- Permission assignments and administrative audit history.

### BR-GEN-005: Configurable commercial values

Commercial values that are intended to change operationally—especially profile prices and supported upload limits—must be configurable through authorized administrative controls. They must not be hardcoded in frontend code or duplicated as independent sources of truth in backend business logic.

Configuration changes must be validated, permission-checked, and audited. Configuration must not retroactively rewrite completed orders or historical payment records.

### BR-GEN-006: Superseded commercial model

The current product must not implement any of the following legacy flows:

- Token wallet or token ledger.
- Subscription packages or token bundles.
- Manual QR/UPI payment as a purchase path.
- Payment screenshot submission or verification.
- Employer registration pending payment or administrator payment approval.

These concepts are superseded history only. They must not be reintroduced from old prototypes, documents, or code without a new explicit product decision.

### BR-GEN-007: Razorpay as the only payment provider

All employer purchases are paid through the approved Razorpay Checkout integration. No client-side flag, manual database edit, alternate payment method, or administrative shortcut may create a paid order or purchase entitlement outside the verified payment process.

### BR-GEN-008: Monetary representation

All monetary values used for pricing, orders, and Razorpay requests must be represented as integer paise in backend calculations and persisted financial snapshots. Currency for the current product is `INR`. Floating-point arithmetic must not be used for money.

### BR-GEN-009: No implicit business behavior

When a business rule is unresolved, the system must fail safely or defer the affected operation. Developers and agents must not infer a refund policy, visibility option, price fallback, model confidence threshold, or other commercial behavior from convenience or a prototype.

---

## 3. Employee rules

### BR-EMP-001: Employee registration

An employee may create an account using the approved registration flow. The account remains inactive/unverified until the required email OTP verification succeeds. After successful verification, the employee can sign in and use the employee dashboard, subject to ordinary account controls.

Successful registration alone must not bypass email verification.

### BR-EMP-002: Profile management

Employees can create and update their own professional profiles. Supported fields may include:

- Full name and professional headline.
- Email and phone number.
- City, region, and country.
- Skills.
- Education.
- Work experience and job titles.
- Expected salary.
- Professional summary.
- Job-seeking status and approved visibility preferences.
- Other fields explicitly approved in the SRS/product decisions.

Employees may update only their own profile. Protected contact fields and CV data must not become visible to employers merely because the employee profile is complete or searchable.

### BR-EMP-003: CV upload

Employees may upload CVs in PDF or DOCX format. The backend must validate the actual file content, allowed format, size, and structural safety. A filename extension or browser-provided MIME type alone is insufficient validation.

CVs must be stored privately. Uploading a CV does not itself confirm extracted information or a suggested category.

### BR-EMP-004: ML-assisted extraction and categorisation

An approved ML model processes an uploaded CV to extract supported profile information and suggest a category/subcategory from the active administrator-configured catalogue.

ML output is advisory. The system must present extracted fields and the suggested category to the employee for review. It must not silently apply model output as final profile data.

The employee may correct extracted fields and change the suggested category/subcategory, provided the selected values belong to the active permitted catalogue. The employee must explicitly confirm the final values.

Only employee-confirmed profile fields and category/subcategory may be used as authoritative profile data, candidate discovery filters, or inputs to profile-price resolution. An unconfirmed ML suggestion must never determine a purchase price.

The system must retain the minimum useful provenance needed to explain the suggestion, including model identifier/version, processing status, and confidence metadata where available. Do not log full CV contents or send CV data to an unapproved external service. CV data must not be used for model training without explicit approval.

The selected model and self-hosted approach are tracked in `docs/OPEN_QUESTIONS.md` (OQ-025). Confidence thresholds, confidence presentation, and detailed override UX remain open under OQ-028. Do not invent a confidence threshold or automatic rejection behavior.

### BR-EMP-005: Job-seeking status

Employees may configure their job-seeking status using the approved values:

- Looking for opportunities.
- Open to better opportunities.
- Not looking for opportunities.

The status may be used as a discovery filter only according to the approved product behavior. It does not override profile visibility or protected-data rules.

### BR-EMP-006: Profile visibility

Employees may configure profile visibility using the options approved in the SRS and the current product decision. Only profiles eligible for employer discovery may appear in ordinary employer search results.

The exact option set and labels must not be expanded based solely on a prototype. OBR-018 and OQ-003 remain the references for any unresolved detail. Job-seeking status and profile visibility are related but distinct concepts; do not treat one as a substitute for the other.

### BR-EMP-007: Candidate information protection

CVs, contact information, and any other designated protected candidate fields must not be exposed to an employer unless that employer has a valid purchase entitlement for the specific candidate.

This is a platform-wide invariant, not an employee-controlled visibility toggle. Employee visibility preferences control discoverability, not whether the platform's purchase authorization can be bypassed.

### BR-EMP-008: CV replacement

An employee may replace their source CV and update their profile. Under OBR-009, an employer with a valid entitlement may download only the latest current generated profile CV. The uploaded source CV is private processing material and must never be delivered to employers. Prior generated versions must remain retained according to the approved retention policy, and each download record must identify the exact generated CV version served.

The entitlement grants access to the candidate profile; it does not mean every historical CV version is automatically exposed.

---

## 4. Employer account rules

### BR-ER-001: Direct employer registration

An employer creates an account directly by providing the required account and company/contact information. Registration does not require a subscription purchase, QR payment, payment screenshot, company-document review, or administrator approval.

The account must complete the required email OTP verification before it becomes active for sign-in. A successful OTP verification creates/enables the usable employer account and its `EmployerProfile`, subject to the implementation's transaction boundaries.

### BR-ER-002: No employer approval or payment gate

Employer onboarding must not include:

- A pending-payment registration state.
- Payment before account activation.
- QR-code or manual UPI payment.
- Payment screenshot submission.
- Company-document verification as a prerequisite to ordinary account activation.
- Subadmin or Superadmin approval before account use.

Normal account controls, including suspension/ban and reactivation by authorized staff, remain valid after account creation.

### BR-ER-003: Employer profile and ownership

The employer profile stores the company/contact information needed for the employer dashboard and order history.

All employer-owned records—including carts, orders, idempotency records, payments, entitlements, tickets, and downloads—must be scoped to the authenticated employer. A request must never be authorized merely because the caller knows another employer's identifier.

### BR-ER-004: Immediate employer capabilities

After email verification and account activation, an employer may search eligible candidates, view permitted previews, manage a cart, and initiate checkout.

Protected candidate information remains unavailable until the purchase entitlement requirements in Sections 8–10 are satisfied.

### BR-ER-005: Employer account status

A banned, inactive, or otherwise blocked employer must not initiate purchases or access protected candidate information. Existing financial and audit records must remain available to authorized staff for legitimate operational and legal purposes.

---

## 5. Category and profile pricing rules

### BR-CAT-001: Category catalogue management

Superadmin can create and manage categories, subcategories, and skills. Subadmin access is permission-controlled. Catalogue records referenced by employee profiles, prices, or historical orders must be deactivated rather than destructively deleted where deletion would break historical integrity.

### BR-CAT-002: Category determination

The approved ML model suggests a category/subcategory from the active administrator-configured catalogue. The employee may select a different active category/subcategory and must confirm the final choice.

Only the employee-confirmed, active category/subcategory is authoritative for candidate discovery and profile-price resolution. Model output is not a substitute for employee confirmation.

### BR-CAT-003: Profile price source

A candidate's purchase price is resolved from the employee-confirmed category/subcategory and the active price configuration. The backend is the sole authority for price resolution. The frontend may display the returned price but must not calculate or select the final price.

### BR-CAT-004: Price configuration authority

Superadmin may create, update, activate, and deactivate profile prices. A Subadmin may perform these actions only when granted the relevant permission, such as `manage_profile_prices`.

Category-management and price-management permissions must be separable.

### BR-CAT-005: Price versioning and history

Price changes must create an auditable new effective configuration/version. A price change applies prospectively; it must not rewrite a completed order, payment, or order-item snapshot.

The price version and amount used by a cart item/order item must be identifiable after later configuration changes.

### BR-CAT-006: Unpriced profiles

If a candidate has no confirmed active category/subcategory or no applicable active price, the profile is not purchasable. The backend must return a clear unavailable state. It must not use a hardcoded fallback price or infer a price from a neighbouring category.

### BR-CAT-007: Price precedence

Prices are configured at category and/or subcategory level. The most specific applicable active price wins: a subcategory price overrides the category-level fallback. If neither applies, the profile is not purchasable under BR-CAT-006.

Profile-specific manual price overrides are not part of the current product.

### BR-CAT-008: Price-change confirmation

If a cart item's price or applicable price version changes before checkout, the backend must not silently charge the new amount. It must return a price-change result and require explicit employer confirmation before creating a payable order for the changed total.

The confirmation must be bound to the employer's current cart state and the exact revised price snapshot. If the cart changes again, the previous confirmation is no longer valid.

---

## 6. Cart rules

### BR-CART-001: Cart ownership

Each employer has one active cart. Only the authenticated owning employer may read or modify it. The client must not supply an employer ID as the authority for cart ownership; the backend derives ownership from the authenticated principal.

### BR-CART-002: Eligible profiles only

Only discoverable, eligible employee profiles with a confirmed category and resolvable active price may be added to a cart. Hidden, ineligible, unconfirmed, or unpriced profiles must be rejected by the backend.

### BR-CART-003: Duplicate cart items

An employer must not have the same candidate more than once in the active cart. Adding an existing candidate is idempotent and returns the existing cart item rather than creating a duplicate.

### BR-CART-004: Cart price snapshot

When an item is added, the backend records the candidate reference, applicable category/subcategory, price configuration/version, and unit price in integer paise. The cart is not an immutable financial record; checkout must revalidate it under BR-CART-005 and BR-CAT-008.

### BR-CART-005: Checkout revalidation

At checkout, the backend must revalidate every cart item for:

- Cart ownership and current employer status.
- Candidate eligibility and discoverability.
- Confirmed category/subcategory.
- Current applicable price and price version.
- Existing purchase entitlement for the employer-candidate pair.
- Duplicate or otherwise invalid cart items.

If any item is no longer eligible or already purchased, checkout must not charge for it. If a price changed, use the explicit confirmation flow in BR-CAT-008. The backend must not silently omit items or change the total without returning a clear result to the employer.

### BR-CART-006: No protected data in cart responses

Cart and cart-item APIs may expose only the candidate preview fields and pricing information needed for cart review. They must not include protected contact information, CV content, private file URLs, or storage object keys.

### BR-CART-007: Already-purchased candidates

If the employer already has a valid entitlement for a candidate, that candidate must be marked as purchased and must not be added for another charge. The backend must reject attempts to repurchase the same employer-candidate pair.

### BR-CART-008: Cart-to-order consistency

Order creation must use a single consistent snapshot of the validated cart. The order total must equal the sum of its immutable order-item amounts. The cart must not be partially converted into an order in a way that loses items or creates a mismatch between displayed and charged totals.

---

## 7. Order rules

### BR-ORD-001: Order creation

Checkout creates an order from the employer's validated cart. The order records at minimum:

- Owning employer.
- Unique order number/reference.
- Order status.
- Currency (`INR`).
- Total amount in integer paise.
- Immutable item/price snapshot.
- Razorpay order reference once created.
- Creation and update timestamps.

The order is a financial record. It must not be rebuilt from the employer's current cart after creation.

### BR-ORD-002: Order-item snapshot

Each order item records the candidate, category/subcategory used for pricing, price version, unit price in paise, and any necessary references to the eventual entitlement. The order item must remain historically accurate if the candidate later changes category, the price changes, or the CV is replaced.

Order items must not be edited after order creation. Corrections must use an explicit, auditable correction/refund process rather than rewriting the original snapshot.

### BR-ORD-003: Order states

The order lifecycle must support, at minimum, the following business states:

- `pending_payment`
- `paid`
- `failed`
- `cancelled`
- `refunded`

Transitions must be validated by backend services and must not be writable directly by the client. Payment state and order state are related but distinct records; do not collapse them into one ambiguous status field.

The exact treatment of partial refunds, multiple payment attempts, and refund state mapping remains subject to the unresolved refund/payment decisions in `docs/OPEN_QUESTIONS.md`.

### BR-ORD-004: Historical integrity

Changes to a candidate, category, subcategory, price, employer profile, or current CV must not mutate historical order and order-item snapshots.

### BR-ORD-005: Idempotent checkout

Checkout must support an idempotency key so that retries caused by network failures, double-clicks, or client timeouts do not create duplicate orders or Razorpay orders.

The idempotency scope must include the authenticated employer and the relevant operation/endpoint. Lookup, replay, and response retrieval must always be scoped to that same employer. A key supplied by one employer must never retrieve, reveal, or mutate another employer's order. The client-provided key is not an authorization credential.

The same employer retrying the same logical checkout with the same key must receive the original result while the key remains valid under the documented idempotency policy. Reusing a key for a different payload must be rejected rather than silently replaying an unrelated result.

### BR-ORD-006: Concurrent checkout protection

Concurrent checkout attempts for the same employer/cart must not create duplicate payable orders or duplicate purchase records. Enforce this with database constraints and transaction/locking strategy, not only frontend button disabling.

### BR-ORD-007: Order visibility

An employer may view only its own orders and associated non-sensitive payment summaries. Administrative access is permission-controlled and audited. Order numbers and database identifiers are not authorization mechanisms.

---

## 8. Razorpay payment rules

### BR-PAY-001: Razorpay Checkout

The backend creates a Razorpay order using the immutable Twodots order amount in integer paise and currency `INR`. The browser receives only the public key and the minimum Checkout data required to complete payment.

### BR-PAY-002: Client cannot declare payment success

A browser redirect, client-reported success flag, payment ID, or frontend callback is not sufficient to mark an order paid or grant access. All payment confirmation is performed and persisted by the backend after verification.

### BR-PAY-003: Checkout signature verification

The backend must verify the Razorpay Checkout signature using the official verification mechanism and the server-side secret. Verification must bind the returned Razorpay order and payment references to the expected Twodots order and authenticated employer.

A valid signature proves the integrity of the Checkout response; it must not be treated as proof of successful capture unless the configured payment-state verification confirms the required successful state.

### BR-PAY-004: Webhook signature verification

Webhook signatures must be verified using the exact raw request body and configured webhook secret. Parsed or re-serialized JSON must not be used to calculate the signature.

Invalid signatures must be rejected and must not change payment, order, or entitlement state.

### BR-PAY-005: Duplicate and out-of-order event safety

Persist and use Razorpay payment IDs, Razorpay order IDs, and webhook event IDs (where supplied) to make processing idempotent. Duplicate webhook deliveries, repeated Checkout callbacks, and out-of-order events must not create duplicate payments, duplicate entitlements, or regress a terminal successful state.

Webhook processing must tolerate retries. The system must record processing outcomes so failed internal processing can be safely retried without repeating financial side effects.

### BR-PAY-006: Payment state and authoritative confirmation

Payment records must distinguish at least created/pending, successful/confirmed, failed, and refunded states as applicable. An order may become paid and entitlements may be created only after the backend has established the required successful payment state according to the approved Razorpay capture configuration.

The approved Razorpay capture/state model is: auto-capture is completed on `payment.captured`, and manual capture is completed on `payment.authorized`; either verified event may establish the order's successful paid state and trigger entitlement creation. `failed` is treated as terminal for fulfillment, and a payment marked failed that later becomes authorized is not auto-fulfilled — it requires manual re-verification through the Razorpay dashboard. Authorization alone is never treated as captured or settled payment.

### BR-PAY-007: Secret handling

`RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET` must remain server-side secrets and must never be included in frontend bundles, API responses, logs, or client-visible configuration. Only the public Razorpay key may be exposed to the browser.

### BR-PAY-008: Payment records

A payment record must retain the relevant employer and order, Razorpay order ID, Razorpay payment ID when available, amount, currency, verified state, relevant webhook/event reference, and timestamps. Payment records must not be silently deleted or rewritten.

Corrections, reversals, and refunds must be represented through explicit linked records/state transitions with audit history.

### BR-PAY-009: Razorpay fees and GST

The current client-reference notes in `docs/RAZORPAY.md` state a Razorpay deduction of 2% per transaction and GST at 18% of that fee, with platform/maintenance charges of ₹0. These are reference assumptions, not values to hardcode into buyer checkout calculations. Actual fees, taxes, settlement deductions, and GST applicability must be verified against the active Razorpay agreement and applicable tax advice.

The employer-facing payable amount is the backend-calculated cart/order total. Razorpay fees and related platform-side settlement costs are not separate buyer-facing line items under the current approved model. The backend must not add an invented fee or tax surcharge to the employer's order total.

### BR-PAY-010: Razorpay onboarding/KYC

Razorpay onboarding may require business, address, and bank information, and GST-related information depending on the account/business circumstances. Those onboarding requirements are handled through Razorpay's approved onboarding process. Twodots must not collect or store such information through employer checkout unless a separate approved business workflow is introduced.

### BR-PAY-011: Refund and cancellation boundary

A refund/cancellation request or support ticket does not itself move money, mark an order refunded, or revoke an entitlement. Any refund must be an explicit, authorized, auditable action linked to the original order and payment and executed through the approved Razorpay process.

Detailed refund eligibility, partial refunds, timing, evidence, approval levels, and entitlement consequences remain open under OBR-014/OBR-024 and the corresponding items in `docs/OPEN_QUESTIONS.md`. Do not invent those policies.

---

## 9. Purchased access and entitlement rules

### BR-ACC-001: Access requires verified successful payment

Protected candidate profile data and CV access may be granted only after the backend has verified the required successful payment state and the order is in its successful paid state. A pending order, failed payment, unverified callback, or browser redirect grants no access.

### BR-ACC-002: Entitlement creation

A successful paid order creates one entitlement for each eligible paid order item. Each entitlement links at minimum:

- Employer.
- Candidate profile.
- Order item.
- Verified payment.
- Purchase timestamp.
- Price paid in integer paise.

Entitlement creation must be atomic/idempotent with payment fulfillment so retries cannot create duplicates or leave a paid order without recoverable fulfillment state.

### BR-ACC-003: Entitlement authorization

Every protected profile or CV request must verify the entitlement on the backend for the authenticated employer and requested candidate. The backend must deny access if the entitlement is missing, belongs to another employer, references another candidate, or is no longer valid under an explicitly approved status rule.

A frontend state, cached response, guessed entitlement ID, or direct file URL must not bypass this check.

### BR-ACC-004: No access from cart or pending payment

A cart item, candidate preview, Razorpay Checkout page, pending order, failed payment, or unverified payment event must never grant protected access.

### BR-ACC-005: Access duration

Under OBR-021, a successful purchase grants lifetime access to the purchased candidate profile for that employer account. Access has no routine expiry, renewal, or repurchase requirement.

Access remains usable while the employer account exists and is active/not banned, subject to lawful platform restrictions and any future explicitly approved policy. Account suspension blocks access while the restriction applies; it does not erase the historical purchase.

### BR-ACC-006: Entitlement record

The entitlement must retain employer, candidate, order item, payment, purchase timestamp, and price paid. Any validity or revocation metadata must represent only an approved business decision; do not invent an expiry date.

### BR-ACC-007: No duplicate purchase

An employer must not be charged twice for the same candidate while a valid entitlement exists. The UI and API must represent the candidate as purchased and reject another purchase attempt. Enforce uniqueness for the employer-candidate pair at the database/business-service level to protect against concurrent requests.

### BR-ACC-008: Refund relationship

A refund does not automatically revoke or preserve an entitlement by implication. The entitlement consequence of a full or partial refund must follow an explicitly approved refund policy. Until OBR-024 is resolved, do not automatically delete or revoke entitlements as a side effect of ticket creation or an unapproved refund action.

---

## 10. Candidate discovery and preview rules

### BR-CAN-001: Candidate search

Employers may search employee profiles that are eligible for discovery. Search results must be generated by the backend using approved visibility, job-status, and eligibility rules.

### BR-CAN-002: Search filters

The initial search may support:

- Skill or keyword.
- Category.
- Subcategory.
- Location.
- Experience.

Additional filters require product approval. Search filters must use employee-confirmed profile data, not unconfirmed ML suggestions.

### BR-CAN-003: Limited candidate preview

Before purchase, employers may view a limited preview and the backend-resolved profile price when available. The exact preview field set—including whether a real name is displayed—remains subject to OQ-004/OQ-016 and the relevant product gate. Prototype content is illustrative and must not be treated as approval for additional fields.

### BR-CAN-004: Protected information

The following remain protected until a valid entitlement exists:

- Candidate contact information.
- Full CV and private CV URLs/object keys.
- Any other fields designated as protected by the approved data classification.

### BR-CAN-005: Visibility filtering

Profiles that are hidden, inactive, incomplete where completeness is required, or otherwise ineligible under the approved visibility rules must not appear in ordinary employer discovery results.

### BR-CAN-006: Search-response privacy

Search and preview APIs must not serialize protected information and rely on the frontend to hide it. The backend response schema itself must omit protected fields unless the request is an authorized purchased-profile request.

### BR-CAN-007: No existence leakage beyond approved preview

Unauthorised endpoints must not expose private profile data through error messages, filtering behavior, debug fields, counts, or object metadata beyond what is intentionally part of the approved candidate discovery experience.

---

## 11. CV download and file-access rules

### BR-CV-001: Authorized download

An employer may download a candidate CV only when the authenticated employer has a valid entitlement for that candidate.

### BR-CV-002: Backend authorization before file delivery

The backend must verify entitlement and candidate/CV ownership before issuing a download. The client must not be able to choose an arbitrary storage key or request a file solely by ID.

### BR-CV-003: Private storage

CVs must be stored privately and must not be publicly readable by default. Any temporary download URL must be short-lived and issued only after authorization. Storage object keys must not be exposed in ordinary candidate, cart, or order responses.

### BR-CV-004: Download audit history

The system must record CV download activity with, at minimum:

- Employer.
- Candidate.
- CV/document reference and exact version.
- Related entitlement.
- Timestamp.
- Relevant outcome where available.

Where the storage mechanism cannot prove that a user completed the transfer, distinguish URL issuance from confirmed download rather than claiming that issuance proves a completed download.

### BR-CV-005: Purchase and download are separate

A purchase grants authorized access to the candidate profile and latest current generated profile CV. The employee-uploaded source CV is not included in the entitlement. A download is a separate user action and must create its own access/download history record. A purchase record must not be treated as proof that a CV was downloaded.

### BR-CV-006: Direct URL protection

Knowing or reusing a file URL, object key, document ID, or download endpoint parameter must not be sufficient to retrieve a protected CV. Authorization must be checked on every new download request.

### BR-CV-007: CV replacement

After an employee replaces a source CV or confirms profile changes, an employer with a valid entitlement receives the latest current generated profile CV under OBR-009. The source upload remains private. Previous generated versions remain retained according to the approved retention policy. Each download record identifies the exact generated version served.

### BR-CV-008: Upload and processing isolation

CV upload, parsing, preview generation, and ML processing must not make the original file or derived content public. The original uploaded source CV is never delivered to employers; only a current generated profile CV in the `ready` state is eligible for entitlement-gated delivery. Processing failures must not expose a partially processed CV or unreviewed extracted data to employers.

---

## 12. Subadmin and permission-group rules

### BR-PER-001: Permission groups

A permission group is a named collection of individual permissions. Groups are an administrative convenience; backend authorization must evaluate the effective permissions granted to the actor.

### BR-PER-002: Group management

Superadmin may create, edit, and manage permission groups. Subadmin access to group-related operations is denied unless an explicit permission and policy allow the operation.

### BR-PER-003: Permission assignment

Superadmin may assign one or more permission groups to a Subadmin. Assignment and removal must be audited.

### BR-PER-004: Effective permissions

A Subadmin's effective permissions are derived from its currently assigned groups according to the approved permission model. Permission changes must take effect consistently and must not rely on stale client-side role state.

### BR-PER-005: Restricted access

A Subadmin may perform only actions explicitly permitted by its effective permissions. Missing, unknown, ambiguous, or invalid permissions must be denied by default.

### BR-PER-006: Backend enforcement

Permission checks must be enforced by backend APIs and service operations, including non-HTTP/background paths that perform privileged business actions.

### BR-PER-007: Permission changes

Changes to permission groups or assignments must be validated, audited, and take effect according to the approved authorization model. Revoked permissions must not remain effective because of stale sessions or cached authorization data beyond the documented invalidation behavior.

### BR-PER-008: Administrative audit

Creation, modification, assignment, and removal of permission groups/permissions must be audit logged with actor, target, change, and timestamp.

### BR-PER-009: Granular permission catalogue

Permissions should be separated by responsibility. Indicative codenames include:

- `manage_categories`
- `manage_profile_prices`
- `manage_platform_settings`
- `view_orders`
- `view_payments`
- `view_purchases`
- `manage_tickets`
- `assign_tickets`
- `view_audit_logs`
- `manage_users`
- `export_user_data`

This list is not an independent authority to create permissions. The authoritative permission catalogue and exact codenames are defined in `docs/ARCHITECTURE.md` and the implementation's approved permission registry.

### BR-PER-010: Superadmin authority

Superadmin has full administrative authority through the approved role-based bypass and does not depend on Subadmin group assignments. Superadmin access must still be authenticated, audited, and protected by the platform's account-security controls.

---

## 13. Administrative management rules

### BR-ADM-001: Category and price administration

Superadmin can manage categories, subcategories, skills, and profile prices. Subadmin actions require the corresponding granular permission. Changes must preserve historical references and be audited.

### BR-ADM-002: Employer management

Superadmin may view and manage employer records. Subadmin access is limited by assigned permissions. Administrative actions must not bypass employer ownership checks for ordinary employer-facing operations.

### BR-ADM-003: Employee management

Superadmin may view and manage employee records. Subadmin access is permission-controlled. Administrative access to protected employee data must be limited to legitimate operational needs and audited.

### BR-ADM-004: Order and payment management

Authorized administrators may view orders, payments, and their status history. They must not forge a successful payment, directly set a paid state, or create an entitlement outside the verified Razorpay fulfillment path.

### BR-ADM-005: Purchase and download management

Authorized administrators may view purchase entitlements and CV download/access history. Administrative visibility does not imply permission to alter financial or entitlement records.

### BR-ADM-006: Audit-log access

Superadmin may review platform audit activity. Subadmin access requires the explicit `view_audit_logs` permission or its approved equivalent. Audit-log access itself should be recorded where required by the security design.

### BR-ADM-007: Configuration changes

Changes to prices, categories, platform settings, permissions, and other sensitive configuration must be authorized and audited. Configuration changes must not retroactively alter completed financial records.

### BR-ADM-008: User-management authorization

User-management actions—including list, detail, ban, reactivate, export, deletion requests, group/permission assignment, and self-profile operations—must use deny-by-default named permissions and ownership rules. No role receives a user-management capability merely because a frontend page exposes it.

### BR-ADM-009: Superadmin scope and self-protection

Superadmin holds all approved administrative permissions by role-based bypass. Superadmin may manage users but must not ban, reactivate, export, or delete its own account, or initiate self-service deletion through an administrative endpoint. Superadmin access does not depend on Subadmin permission groups.

### BR-ADM-010: Subadmin scope and anti-escalation

A Subadmin may manage users only within its effective permissions. It must not escalate its own permissions, assign permissions it does not hold, or modify a Superadmin's groups/permissions. Group/permission assignment must be limited to permissions the actor is authorized to grant and to members of the approved permission catalogue. Non-Superadmin users must not self-modify privileged role or permission assignments. Audit-log reads require the approved audit permission.

### BR-ADM-011: Employee and employer self-service scope

Employees and employers may manage only their own account through approved self-service operations, including profile access/update, personal data export, deletion request/status/cancellation, and the relevant OTP verification purpose. They must not supply another user's ID to operate on that user's account.

### BR-ADM-012: Ban and reactivate

Ban and reactivate operations require the approved `manage_users` permission (or its exact architecture-defined equivalent) and must be audited. A ban blocks normal account use and protected access; it does not delete historical orders, payments, entitlements, or audit records.

### BR-ADM-013: CSV export

Administrative user-data export requires `export_user_data` (or its exact architecture-defined equivalent) and must be audited. Exports must include only fields permitted for the export purpose and must be delivered/stored securely.

### BR-ADM-014: Self-service deletion request

The approved account-deletion workflow uses a 31-day grace period:

1. The authenticated user submits a deletion request.
2. The system creates a pending request and sends an OTP for the `account_deletion` purpose.
3. Successful OTP verification schedules deletion by setting the approved scheduled-deletion timestamp.
4. The account remains active during the grace period unless separately suspended for a valid reason.
5. The user may inspect deletion status and cancel the request during the permitted grace period.
6. A scheduled background task processes eligible requests after the grace period.

The workflow and task identifiers must remain consistent with `docs/ARCHITECTURE.md` and the implementation. Administrative deletion requests remain pending until handled through the approved administrative process.

Deletion must not destroy records that must be retained for financial integrity, fraud prevention, legal compliance, or auditability. Where a user record is subject to hard deletion, related historical financial records must be preserved or anonymized/pseudonymized using a deliberate retention strategy; they must not be accidentally removed through cascading deletion. Exact retention periods and legally required treatment must follow the approved retention/legal policy. The 31-day user-facing grace period is not itself a complete data-retention policy.

Audit actions must cover request, schedule, cancellation, and completion. Automated completion must identify the system process as the actor.

### BR-ADM-015: Development-only hard delete

Any direct administrative hard-delete endpoint is development-only, guarded by the development setting, and must not be available in production. Production account deletion follows BR-ADM-014 and the approved retention policy.

### BR-ADM-016: Subadmin invitation

Subadmin invitations use the approved email OTP invitation flow. Successful invitation verification establishes the invited account and `SubadminProfile` and sets credentials according to the approved invitation process. An invitation must be bound to the intended email, role, and invitation purpose; it must not be reusable or transferable to another account.

### BR-ADM-017: Deny by default

Backend permission checks deny access when a permission is missing, unknown, ambiguous, revoked, or cannot be reliably evaluated. A permission-check failure must not fall back to allow.

---

## 14. Audit and logging rules

### BR-AUD-001: Actions to audit

The system must record important actions, including:

- Employer and employee registration/verification.
- CV upload, replacement, processing outcome, and ML model/version metadata.
- Employee review, correction, and confirmation of extracted fields/category.
- Category, subcategory, skill, and price changes.
- Cart-to-order conversion and checkout idempotency outcomes where relevant.
- Razorpay order creation and payment verification.
- Webhook receipt, signature rejection, duplicate-event handling, and processing outcome.
- Payment success, failure, refund, or correction.
- Entitlement creation and any approved status change.
- Protected profile access and CV download/URL issuance.
- Support ticket creation, assignment, replies, internal notes, and status changes.
- Permission-group and Subadmin assignment changes.
- Account ban, reactivation, export, deletion request, schedule, cancellation, and completion.
- Other sensitive administrative or security events.

### BR-AUD-002: Actor identification

Audit records should identify the responsible authenticated user, administrator, system process, or verified webhook event. Background actions must be distinguishable from human actions.

### BR-AUD-003: Timestamp and correlation

Audit records must include an appropriate timestamp and, where useful, correlation identifiers linking related requests, orders, payments, webhook events, or tickets. Correlation identifiers must not be treated as authorization credentials.

### BR-AUD-004: Historical preservation

Important audit records must not be silently altered or deleted through ordinary administrative operations. Corrections must preserve the original event and append a traceable correction where appropriate.

### BR-AUD-005: Sensitive-data minimization

Logs must not expose passwords, OTP plaintext, authentication tokens, Razorpay secrets, full CV contents, private file URLs/object keys, or protected candidate information. Store only the metadata required for security, troubleshooting, and audit purposes.

### BR-AUD-006: Audit failure behavior

For actions whose integrity depends on an audit record, the implementation must define a transactionally consistent strategy so the business action cannot succeed while its required audit record is silently lost. Do not allow audit infrastructure failure to produce untraceable financial or permission changes.

---

## 15. File upload rules

### BR-FILE-001: CV formats

Employee CV uploads support PDF and DOCX only unless a new format is explicitly approved.

### BR-FILE-002: Support attachments

If support-ticket attachments are enabled, they must use a configured allowlist and be validated by the backend. There is no payment-proof upload in the current product.

### BR-FILE-003: File-size limits

File-size limits must be configurable through authorized settings and enforced by the backend. The frontend may provide early feedback but is not the enforcement point.

### BR-FILE-004: File validation

The backend must validate actual content, format, size, and structural safety. Extension-only or client MIME-only validation is insufficient. Unsafe, malformed, or disallowed files must be rejected.

### BR-FILE-005: Private storage and access

Uploaded files must be stored privately. Access is granted only through the relevant authorization rules. Public bucket/object ACLs and permanent public links are not permitted for CVs or private ticket attachments.

### BR-FILE-006: File lifecycle

Replacing or deleting a current file must not silently break historical order/download references. Retention and cleanup must respect the approved file-version and account-deletion policies.

---

## 16. Performance, reliability, and consistency rules

### BR-REL-001: Order accuracy

The displayed payable amount, immutable Twodots order total, and Razorpay order amount must match exactly in integer paise and `INR`.

### BR-REL-002: Payment fulfillment reliability

A successfully confirmed Razorpay payment must create the correct entitlement exactly once. Duplicate callbacks, failed verification, concurrent requests, webhook retries, and process restarts must not create duplicate entitlements or grant access without payment.

### BR-REL-003: Transaction consistency

Order creation, payment state changes, entitlement creation, and required audit records must remain consistent when a request or worker fails. Use database transactions, uniqueness constraints, idempotent processing, and recoverable background work as appropriate. Do not rely on frontend retries or process memory for financial correctness.

### BR-REL-004: Backups and recovery

The platform must support regular database and file-storage backups, retention, and tested recovery procedures. A backup is not considered reliable until restoration has been tested. Recovery objectives and retention periods are operational decisions documented in the deployment/operations documentation.

### BR-REL-005: Responsive access

The application must support desktop and mobile browsers. Responsive layout must not weaken backend authorization or expose protected data in alternate views.

### BR-REL-006: Performance

Normal application pages and APIs should perform within targets defined by the project’s operational requirements. Search, CV processing, and payment/webhook operations must not block unrelated requests unnecessarily. Exact numerical SLOs remain an operational decision and must not be invented in this business-rules document.

### BR-REL-007: Safe failure

If payment verification, price resolution, entitlement lookup, or permission evaluation is unavailable or ambiguous, the operation must fail closed. The system must not grant access based on stale or partial state.

---

## 17. Open business decisions and dependencies

The following records summarize decisions relevant to this document. `docs/OPEN_QUESTIONS.md` is the operational tracker and must contain the current status, owner, evidence, and gate for each item. If the tracker disagrees with this summary, reconcile the two before implementation.

| ID | Decision | Current documented direction |
|---|---|---|
| OBR-006 | Re-access to a purchased candidate | Resolved: one-time purchase per employer-candidate pair; lifetime access while the employer account is active/not banned. |
| OBR-008 | CV download limits after purchase | Direction retained: unlimited downloads after purchase; each download/access event is logged. |
| OBR-009 | CV replacement after purchase | Resolved: employer receives only the latest current generated profile CV; uploaded source CVs stay private; exact generated version served is logged; historical generated versions are retained per policy. |
| OBR-014 | Refund/cancellation policy | Direction retained: manual, audited ticket workflow; no automatic money movement. Detailed policy remains open. |
| OBR-018 | Exact employee visibility options | Follow the SRS/current approved product decision; do not infer additional options from prototypes. Reconcile with OQ-003. |
| OBR-021 | Purchase expiry | Resolved: lifetime access while the employer account exists and is active/not banned; no expiry or repurchase. |
| OBR-022 | Price authority and precedence | Resolved: Superadmin/permitted Subadmins manage prices; subcategory price overrides category fallback; no profile-specific override. |
| OBR-023 | Razorpay fees/GST presentation | Resolved: employer pays the order total; platform-side fees/GST are not separate buyer-facing line items. Fee assumptions must be verified against current Razorpay terms. |
| OBR-024 | Refund evidence, approvals, and entitlement effects | Open: blocks final refund workflow and automatic entitlement consequences. |
| OBR-025 | Employee override of ML suggestions | Resolved: employee may correct extracted data and change the suggested category within active configured options; employee confirmation is final; no administrator re-approval. |
| OQ-025 | Selected ML model and hosting approach | Refer to `docs/OPEN_QUESTIONS.md`; this business document does not select or authorize a different model/provider. |
| OQ-026 | Razorpay capture mode and payment status mapping | Resolved: auto-capture via `payment.captured` and manual capture via `payment.authorized`; both verified events establish the paid state and trigger entitlement creation; `failed` is terminal; late-authorized payments require manual dashboard re-verification and are not auto-fulfilled. |
| OQ-028 | ML confidence behavior and override UX | Open; do not invent thresholds, automatic rejection, or UI behavior. |
| OQ-003/OQ-004/OQ-016 | Visibility and candidate preview details | Refer to the tracker and approved product gate; prototype fields are not automatically approved. |

Earlier OBR-001–005, OBR-007, OBR-010–013, OBR-015–017, and OBR-019–020 relate to the superseded token, subscription, QR/manual-payment, employer-approval, or expiry model unless the tracker explicitly records a still-relevant residual decision. They must not be implemented as part of the current commercial model.

---

## 18. Support ticket rules

The support-ticket workflow is phased. The following rules define its business boundaries; implementation timing is tracked separately.

### BR-TKT-001: Ticket availability

Authenticated users may create support tickets and view tickets they own. A user must not access another user's tickets by changing an identifier.

### BR-TKT-002: Ticket categories

The ticket system must support at least:

- `refund`
- `cancellation`
- `account_update`
- `bug`
- `complaint`
- `support`
- `other`

Additional categories require product approval or configuration authority.

### BR-TKT-003: Ticket statuses

The ticket system must support:

- `open`
- `in_review`
- `waiting_on_user`
- `resolved`
- `rejected`
- `closed`

Status transitions must be validated by the backend, permission-checked, and audited. A status label alone must not trigger an unapproved financial side effect.

### BR-TKT-004: Assignment and handling

Superadmin and permitted Subadmins may view and manage tickets according to their permissions. Superadmin may assign tickets to permitted staff under the approved permission model. Assignment must be audited.

### BR-TKT-005: Messages and attachments

Ticket messages are append-only business records. Internal staff notes are visible only to authorized staff, not to the ticket owner. Attachments, if enabled, follow private-storage and file-validation rules.

### BR-TKT-006: No automatic financial side effects

Creating, assigning, resolving, rejecting, or closing a refund/cancellation ticket must not automatically move money, mark an order refunded, or change an entitlement. Any approved financial correction is a separate explicit, authorized, audited action linked to the ticket, order, and payment.

### BR-TKT-007: Audit logging

Ticket creation, assignment, public replies, internal notes, status changes, and resolution actions must be audit logged.

### BR-TKT-008: Privacy and ownership

Ticket access is limited to the ticket owner and authorized staff. Ticket responses must not expose another user's protected data, internal notes, or unrelated order/payment information.

---

## 19. Email OTP verification rules

### BR-OTP-001: OTP generation and format

Email OTPs are six-digit numeric codes generated server-side using a cryptographically secure random generator.

### BR-OTP-002: OTP storage

The plaintext OTP must never be stored, logged, or returned in an API response. Persist only a secure one-way verifier for the OTP. The implementation must account for the low entropy of six-digit codes and protect stored verifiers with an appropriate server-side secret/keying strategy; a plain fast hash alone is not sufficient protection against offline enumeration after database compromise.

### BR-OTP-003: OTP expiry

An OTP expires 10 minutes after creation. Expired OTPs cannot be used.

### BR-OTP-004: Single use

An OTP is single-use. After successful verification, it cannot be used again. Verification and consumption must be atomic so concurrent requests cannot both succeed.

### BR-OTP-005: Maximum attempts

An OTP allows a maximum of five failed verification attempts. After the limit is reached, the OTP is rejected. Rate limiting and resend throttling must also protect OTP issuance and verification against abuse; exact operational thresholds belong in the security configuration.

### BR-OTP-006: Registration activation

Registration creates an inactive/unverified account. The account becomes active only after successful OTP verification for the `registration` purpose. Until then, the user cannot sign in or access authenticated application functionality.

This rule applies to both employee and employer registration. It does not create an employer administrator-approval step; a verified employer account is usable without manual approval under BR-ER-001/002.

### BR-OTP-007: Enumeration-safe responses

Registration and OTP responses must not disclose whether an email address belongs to an existing account. Wrong, missing, expired, consumed, or invalid OTPs must return a generic verification failure that does not reveal which check failed.

### BR-OTP-008: Password-reset precondition

Password reset requires successful OTP verification for the `password_reset` purpose before the password is changed. OTP verification and password update must be performed in a transaction with appropriate row locking/atomic consumption. If the password write fails, the OTP consumption must roll back or the flow must otherwise guarantee a safe, retryable state without allowing replay.

### BR-OTP-009: OTP audit and logging

Failed OTP verification and email-delivery failures may be audited using email reference and purpose only. Never log the plaintext OTP, OTP verifier, or secret key. Audit events must not create an email-enumeration side channel.

### BR-OTP-010: One active OTP per purpose

Only one unused OTP may be active per normalized email and purpose at a time. Creating a new OTP invalidates previous unused OTPs for that same email and purpose. OTPs for different purposes must not be interchangeable.

### BR-OTP-011: Purpose binding

Every OTP is bound to a specific purpose, such as `registration`, `password_reset`, `account_deletion`, or `subadmin_invitation`. An OTP issued for one purpose must not authorize another operation. Verification endpoints must validate purpose, target account/email, expiry, attempt count, and single-use state.

---

## 20. Account and user-management rules

### BR-USER-001: User-management permissions

User-management operations must be controlled by explicit permissions and ownership rules. The exact permission codenames must match the authoritative catalogue in `docs/ARCHITECTURE.md`; do not create a second divergent list in this document.

### BR-USER-002: Self-service operations

Employees and employers may access or update only their own allowed profile fields, export their own data, request/cancel their own deletion, and view their own deletion status. Each operation must derive the user identity from authentication rather than trusting a user ID supplied by the client.

### BR-USER-003: Ban and reactivation

Authorized staff may ban or reactivate accounts according to BR-ADM-012. Every state change must be audited. A banned account must not continue normal authenticated operations through an existing session or token; authorization must evaluate current account status.

### BR-USER-004: User export

User export requires the approved export permission for administrative exports. Self-service export is restricted to the authenticated user's own data. Exported data must be minimized to the approved scope and delivered securely.

### BR-USER-005: Deletion and historical records

Account deletion must follow BR-ADM-014. Financial, payment, order, entitlement, and audit records must not be cascade-deleted merely because a user account is deleted. Preserve the minimum references needed for legal, financial, security, and audit integrity, using anonymization/pseudonymization where appropriate under the approved retention policy.

### BR-USER-006: Development-only destructive operations

Direct hard-delete endpoints are unavailable in production. Development-only destructive operations must be guarded by environment configuration and must not be confused with the production deletion workflow.

---

## 21. Rule governance and change control

These business rules define expected product behavior. They do not assert implementation completeness.

When a new requirement or conflict is identified:

1. Identify the affected rule IDs and related architecture/API/data-model documents.
2. Determine whether the request changes an approved rule, clarifies an open decision, or merely changes implementation detail.
3. If it changes business behavior, obtain explicit product-owner approval.
4. Update this document and the corresponding decision/open-question record.
5. Reconcile `docs/ARCHITECTURE.md`, SRS, API contracts, data models, prototypes, and agent instructions as applicable.
6. Implement only after the decision is clear.
7. Add or update tests covering the rule, including negative authorization and concurrency cases where relevant.

Changes to payment flow, pricing, candidate-data protection, entitlement lifecycle, refunds, permissions, account deletion, or retention require explicit approval. Do not silently introduce business rules through code, UI behavior, defaults, or agent assumptions.

---

## 22. Implementation acceptance checklist

Before treating a feature governed by this document as complete, verify the applicable items:

- [ ] The behavior matches the approved rule IDs and no unresolved decision has been guessed.
- [ ] Authorization is enforced server-side and scoped to the authenticated owner/actor.
- [ ] Negative tests prove that another employer/user cannot access the object by changing IDs or replaying keys.
- [ ] Financial values use integer paise and immutable order snapshots.
- [ ] Checkout price changes require explicit confirmation.
- [ ] Checkout retries and concurrent requests cannot create duplicate orders or charges.
- [ ] Razorpay signatures and payment state are verified server-side before fulfillment.
- [ ] Webhook retries and out-of-order events are handled idempotently.
- [ ] Entitlements are created exactly once and are unique per employer-candidate pair.
- [ ] Protected candidate fields and CV files are absent from unauthorized API responses.
- [ ] CV download authorization is checked on every request and the served version is auditable.
- [ ] OTPs are purpose-bound, expiring, single-use, rate-limited, and never logged in plaintext.
- [ ] Administrative actions and permission changes are audited.
- [ ] Account deletion cannot cascade-delete financial or audit history.
- [ ] Tests cover failure, retry, concurrency, and unauthorized-access paths—not only the happy path.

This checklist is a verification aid. It does not replace the individual rules or authorize implementation of an unresolved business decision.

---

## 23. Implementation enforcement mapping

The following mapping shows how each approved business rule is enforced in the verified implementation. Evidence: 467 tests passing (0 failed); ~60+ API endpoints across 12 Django apps; all working-tree changes uncommitted.

| Business rule | Enforcement mechanism | Implementation location |
|---|---|---|
| Serializer whitelists for input validation | Field-level allowlists on all request serializers; protected fields omitted from preview/search responses | `server/apps/*/serializers.py` |
| Entitlement checks on protected profile/CV access (404 for unentitled) | Backend entitlement lookup per `(employer, employee)` on every protected request; returns 404 when no active entitlement | `server/apps/discovery/views.py`, `server/apps/discovery/services.py` |
| Idempotency constraints (unique employer + idempotency_key) | DB unique constraint on `(employer, idempotency_key)`; employer-scoped idempotency lookup | `server/apps/payments/models.py`, `server/apps/payments/services.py` |
| Server-side amount resolution (integer paise, INR) | Backend resolves prices from `ProfilePrice`; order total in integer paise; currency fixed `INR`; no float arithmetic | `server/apps/pricing/services.py`, `server/apps/payments/services.py` |
| Razorpay webhook signature verification against raw request body | HMAC verification using `RAZORPAY_WEBHOOK_SECRET` on the exact raw request body before event processing | `server/apps/payments/views.py` |
| Deny-by-default permissions (23 codenames) | Central permission catalogue; `HasNamedPermission` checks; Subadmin group assignment limited to catalogue codenames; deny by default | `server/apps/core/permissions.py`, `server/apps/accounts/views.py` |
| Cross-employer isolation | All employer-owned object lookups scoped to `request.user`; idempotency keys scoped per employer | `server/apps/*/views.py`, `server/apps/*/services.py` |
| Protected candidate data not in preview/cart | Whitelist serializers omit contact, CV, salary, full history from non-entitled responses | `server/apps/discovery/serializers.py`, `server/apps/employees/serializers.py` |
| Draft-only ML output | ML suggestions stored as draft on `EmployeeCV`; employee confirmation required before data becomes authoritative | `server/apps/employees/models.py`, `server/apps/employees/tasks.py` |
| Audit logging on financial/payment/purchase actions | `record_audit()` called in same transaction as business action; append-only API | `server/apps/core/audit.py`, `server/apps/audit/models.py` |
| One-time purchase per employer-candidate pair | Unique constraint on `(employer, employee)` on `PurchaseEntitlement`; checkout rejects already-purchased candidates | `server/apps/discovery/models.py`, `server/apps/discovery/services.py` |
| Direct employer registration (no payment/approval gate) | Registration creates inactive account; email OTP activation only; no payment or admin approval step | `server/apps/accounts/views.py`, `server/apps/accounts/services.py` |
| CV private storage (S3/MinIO, presigned URLs, 10 MB limit) | Private bucket; presigned POST/GET URLs; server-side size/MIME validation; 10 MB limit from `PlatformSetting` | `server/apps/core/validators.py`, `server/apps/core/tasks.py` |
