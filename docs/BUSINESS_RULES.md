# Twodots — Business Rules

**Document:** `docs/BUSINESS_RULES.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Approved baseline with pay-as-you-go/Razorpay and ML-assisted CV workflow amendments (2026-12-14)

---

## 1. Purpose

This document defines the business rules governing Twodots.

It establishes how direct employer registration, employee categorization, profile pricing, candidate discovery, cart and checkout, Razorpay payments, purchased access, CV downloads, permissions, and administrative operations must behave.

These rules are authoritative for implementation once approved.

If an implementation requirement conflicts with an approved business rule, the conflict must be identified and resolved before implementation.

---

## 2. General Rules

### BR-GEN-001: Role-Based Access

The platform has four primary roles:

- Employee
- Employer
- Subadmin
- Superadmin

Each role must have access only to its permitted functionality.

### BR-GEN-002: Backend Authorization

All important access restrictions must be enforced by the backend.

Hiding a button, page, or menu item in the frontend does not constitute authorization.

### BR-GEN-003: Administrative Auditability

Important administrative, payment, purchase, access, and permission-changing actions must be recorded in audit logs.

### BR-GEN-004: Data Integrity

The platform must preserve the correctness of:

- Employer account status.
- Employee category/subcategory assignment and the employee's final confirmation.
- ML extraction/categorisation metadata, including model version and confidence, without logging full CV contents.
- Profile price configuration and versions.
- Cart ownership and contents.
- Order and order-item snapshots.
- Razorpay payment state.
- Purchase entitlements.
- CV download history.
- Support tickets and refund/cancellation decisions.
- Administrative activity.

### BR-GEN-005: Configurable Commercial Values

Commercial values must be configurable through the administrative system.

They must not be hardcoded into frontend or backend business logic.

### BR-GEN-006: Superseded Commercial Model

The platform must not implement a token wallet, token ledger, subscription package, manual QR payment, payment-screenshot verification, or administrator payment-approval workflow.

These were part of an earlier model and are recorded only as superseded history in `docs/OPEN_QUESTIONS.md`.

### BR-GEN-007: All Payments Through Razorpay

All payments on Twodots are made through Razorpay.

No alternative payment path may grant an order, payment, or purchase entitlement.

---

## 3. Employee Rules

### BR-EMP-001: Employee Registration

Employees must be able to register for an account and access the employee dashboard after successful registration.

### BR-EMP-002: Profile Management

Employees can create and update their professional profiles.

The profile may contain:

- Full name.
- Email.
- Phone number.
- Location.
- Skills.
- Education.
- Experience.
- Jobs/job titles.
- Expected salary.
- Professional summary.
- Other approved profile fields.

### BR-EMP-003: CV Upload

Employees can upload CVs in PDF or DOCX format.

The system must validate the uploaded file's type and size.

### BR-EMP-004: ML-Assisted CV Extraction and Categorisation

An approved ML model scans the uploaded CV, extracts supported profile information, and suggests a category/subcategory from the active categories configured by Superadmin or permitted Subadmins.

ML output is advisory. Extracted fields and the suggested category must be shown to the employee for review and must not be auto-applied as final profile data.

The employee may manually correct extracted details and may change the suggested category within the active administrator-configured category list.

The employee must give final confirmation. Only confirmed details and the confirmed category become effective for the profile and for price resolution.

The selected pre-trained model and self-hosted approach are recorded in OQ-025. Confidence behavior and detailed override UX remain pending OQ-028 and must not be invented. The backend must record the model/version and confidence metadata needed to explain the suggestion without logging full CV contents. Resume data must not be sent to an unapproved external service or used for training without explicit approval.

### BR-EMP-005: Job Preferences

Employees can configure their job-seeking status:

- Looking for opportunities.
- Open to better opportunities.
- Not looking for opportunities.

### BR-EMP-006: Profile Visibility

Employees can configure their profile visibility using the options supported by the platform.

Only profiles eligible for discovery should appear in employer search results.

Exact visibility options follow the SRS until changed by explicit product decision (OBR-018). The prototype (`employee-visibility-preferences.html`) illustrates job-status/availability choices and correctly presents contact/CV protection as a platform invariant, not a toggle (BR-EMP-007, OQ-003); its exact option labels are illustrative pending OQ-003/OBR-018 confirmation.

### BR-EMP-007: Candidate Information Protection

Employee CVs and protected contact information must not be exposed to employers without a valid purchase entitlement for that employer–candidate pair.

This is a platform invariant. It is not an employee-controlled toggle (OQ-003).

---

## 4. Employer Account Rules

### BR-ER-001: Direct Registration

An employer creates an account directly by providing the required account and company/contact information.

A successful registration creates an active employer `User` and `EmployerProfile`.

### BR-ER-002: No Approval Step

Employer account creation must not require:

- A pending registration state.
- Payment before account use.
- A QR code payment.
- A payment screenshot.
- A company-document verification step.
- Administrator approval.

Normal account controls such as banning (`is_active`) remain valid after creation.

### BR-ER-003: Employer Profile

The employer profile stores company/contact details used in the employer dashboard and order history.

Employer-owned records must be scoped to the authenticated employer on the backend; an employer must never be able to act on another employer's cart, order, payment, or purchase.

### BR-ER-004: Immediate Employer Capabilities

After account creation, an employer can search candidates, view previews, manage a cart, and check out.

Protected candidate data remains unavailable until BR-PAY and BR-ACC conditions are satisfied.

---

## 5. Category and Profile Pricing Rules

### BR-CAT-001: Category Management

Superadmin can create and manage categories, subcategories, and skills.

Subadmin access must be permission-controlled.

### BR-CAT-002: Category Determination

The approved ML model suggests an employee category/subcategory from the uploaded CV and extracted information.

The suggestion must be selected from the active categories and subcategories configured by Superadmin or permitted Subadmins. Examples from the product owner are IT, Software Developer, CA, and Law, with subcategories such as WordPress.

The employee may change the suggested category within that active administrator-configured list and must confirm the final category. Only the confirmed category is effective for discovery filters and price resolution; an unconfirmed model suggestion must not be used.

The selected pre-trained model and self-hosted approach are recorded in OQ-025. Confidence behavior and detailed override UX remain pending OQ-028 and must not be invented.

### BR-CAT-003: Profile Price Source

Each candidate profile's price is derived from its employee-confirmed, active category/subcategory.

The backend is the only authority that resolves the applicable price. The frontend may display a backend-provided price but must not choose or compute the final price.

### BR-CAT-004: Configuration Authority

Superadmin may create, update, activate, and deactivate profile prices.

Subadmins may do so only when granted the relevant permission.

Separate permissions may be used for category management and price management.

### BR-CAT-005: Price Versioning

Profile price changes must be versioned and effective only for future carts and orders.

A completed order must retain the price and price version that applied when the order was created.

### BR-CAT-006: Unpriced Profiles

If an employee has no confirmed, active category or no applicable active price, the profile must not be offered for purchase.

The backend must return a clear "price unavailable" state; it must not fall back to a hardcoded default price.

### BR-CAT-007: Price Authority and Precedence

Superadmin and permitted Subadmins (`manage_profile_prices`) set profile prices.

Prices are configured by category/subcategory. The most specific active price wins: a subcategory price overrides a category-level fallback price. If neither applies, the profile is not purchasable (BR-CAT-006).

Profile-specific manual overrides are not part of the current product.

---

## 6. Cart Rules

### BR-CART-001: Cart Ownership

Each employer has one active cart.

Only the owning employer can view or modify their cart. The client must never supply an employer ID for cart operations.

### BR-CART-002: Eligible Profiles Only

Only eligible, discoverable employee profiles with a resolvable active price may be added to the cart.

Hidden, ineligible, or unpriced profiles must be rejected by the backend.

### BR-CART-003: Duplicate Items

An employer must not hold the same candidate profile in the cart more than once.

Adding an existing item is idempotent and returns the existing cart item.

### BR-CART-004: Backend Price Resolution

When a profile is added, the backend records:

- Candidate profile.
- Applicable category/subcategory.
- Applicable profile price version.
- Unit price in integer paise.

### BR-CART-005: Price Change Handling

At checkout, the backend must revalidate each cart item against the current approved price.

If a price changed after the item was added, checkout must return a price-change response requiring explicit employer confirmation before a new order is created. The employer must never be silently charged a different amount.

### BR-CART-006: No Protected Data in Cart

Cart endpoints expose only the information needed to identify the candidate preview and price.

Cart and cart-item responses must not include protected contact information, CV files, or CV object keys.

### BR-CART-007: Already-Purchased Profiles

If a profile is already covered by a purchase entitlement, checkout must not charge again.

Already-purchased profiles must be excluded or rejected as already owned, not repriced or repurchased.

---

## 7. Order Rules

### BR-ORD-001: Order Creation

Checkout creates an immutable order from the employer's cart.

The order must capture:

- Employer.
- Order number.
- Order status.
- Cart/price snapshot.
- Total amount in integer paise.
- Currency `INR`.
- Razorpay order reference, once created.
- Creation and update timestamps.

### BR-ORD-002: Order Items

Each order item must capture:

- Candidate profile.
- Category/subcategory used for pricing.
- Price version.
- Unit price in paise.
- Protected-data access reference, if created later.

Order items must not be edited after order creation.

### BR-ORD-003: Order States

Orders must support at least:

- `pending_payment`
- `paid`
- `failed`
- `cancelled`
- `refunded`

State transitions must be one-way and permission/service controlled.

### BR-ORD-004: Historical Integrity

Changing a category, subcategory, or price must not alter any existing order or order item.

### BR-ORD-005: Idempotent Checkout

Repeated checkout requests using the same idempotency key must return the same order instead of creating duplicate orders or Razorpay orders.

---

## 8. Razorpay Payment Rules

### BR-PAY-001: Razorpay Only

All payments are made through Razorpay Checkout.

The backend creates a Razorpay order using the immutable order amount in integer paise and currency `INR`.

### BR-PAY-002: Client Cannot Confirm Payment

A client-reported success status, payment ID, or browser redirect is not sufficient to mark an order paid or grant access.

### BR-PAY-003: Checkout Signature Verification

The backend must verify the Razorpay Checkout response using Razorpay's signature-verification helper before accepting the payment result.

### BR-PAY-004: Webhook Verification

The backend must verify webhook signatures against the raw request body and the configured webhook secret.

Parsed or re-serialized JSON must not be used for signature verification.

### BR-PAY-005: Duplicate Event Safety

Razorpay payment IDs, order IDs, and webhook event IDs must be stored and used to make payment handling idempotent.

Duplicate callbacks or repeated webhook deliveries must not create duplicate payments, entitlements, or audits with financial effect.

### BR-PAY-006: Payment State

The platform must support payment states sufficient to distinguish:

- Created/pending.
- Successful and confirmed according to the configured capture mode.
- Failed.
- Refunded.

The exact capture mode and status mapping are pending OQ-026.

### BR-PAY-007: Secret Handling

`RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET` must remain server-side secrets.

Only the public Razorpay key may be exposed to the browser for Checkout.

### BR-PAY-008: Payment Records

Payment records must retain:

- Employer.
- Order.
- Razorpay order ID.
- Razorpay payment ID, where available.
- Amount and currency.
- Verified status.
- Relevant webhook event/reference.
- Timestamp.

Payment records must never be silently deleted or rewritten.

### BR-PAY-009: Platform Fees and GST

The documented Razorpay deductions are 2% per transaction and GST at 18% of that 2%. Platform charges and maintenance charges are ₹0. These values are preserved from `docs/RAZORPAY.md` as client-reference context.

GST applicability depends on whether Twodots is registered, or can register, as an individual business.

The employer-facing payable amount is the cart/order total in INR (sum of backend-resolved profile prices). Razorpay fees/GST are platform-side settlement costs and are not added as separate buyer-facing line items. The backend must not invent or hardcode fee deductions in checkout totals.

### BR-PAY-010: KYC Information

Razorpay onboarding requires proof of address and bank details. GST registration is conditional as described in BR-PAY-009.

The application must not collect or store these details through employer checkout unless an approved onboarding workflow is added.

---

## 9. Purchased Access Rules

### BR-ACC-001: Access Requires Successful Payment

Protected profile data and CV access must be granted only after a payment is verified under BR-PAY and the order is in a successful state.

### BR-ACC-002: Purchase Entitlement

A successful payment creates one purchase entitlement per paid order item, linking:

- Employer.
- Candidate profile.
- Order item.
- Payment.
- Purchase timestamp.

### BR-ACC-003: Entitlement Authorization

Every protected profile or CV request must verify the entitlement on the backend.

The backend must deny access when the entitlement is missing, belongs to another employer, or belongs to another candidate.

### BR-ACC-004: No Charge Without Order

A cart item, candidate preview, Razorpay Checkout page, or pending order must not grant protected access.

### BR-ACC-005: Access Duration

A successful purchase grants lifetime access to the purchased candidate profile for that employer account (OBR-021).

Access remains available while the employer account exists and is not banned. There is no expiry, renewal, or repurchase flow for the same purchased profile.

### BR-ACC-006: Access Record

Successful purchase access must create a record containing:

- Employer.
- Candidate.
- Order item.
- Payment.
- Timestamp.
- Price paid in paise.
- Applicable access validity metadata, once approved.

### BR-ACC-007: Repurchase Behavior

Charging an employer twice for the same purchased candidate profile is prohibited.

If a profile is already purchased, the UI and API must show it as purchased and must not offer checkout for it again.

Any approved refund or cancellation is handled through the ticket workflow and audited payment correction; it does not automatically originate from a browser action.

---

## 10. Candidate Discovery Rules

### BR-CAN-001: Candidate Search

Employers must be able to search eligible employee profiles.

### BR-CAN-002: Search Filters

Candidate search should support filters such as:

- Skill or keyword.
- Category.
- Subcategory.
- Location.
- Experience.

Additional filters may be introduced after product approval.

### BR-CAN-003: Limited Candidate Preview

Before purchasing a profile, employers may view a limited candidate preview.

The price of the profile may be shown in the preview.

*Interim prototype note (not a rule change): the current wireframes show an anonymous candidate label with headline, skills, experience, city, category, backend price, and a locked contact/CV block. The exact preview field set and whether a real name is shown remain OQ-004/OQ-016 (Gate G5); implement from that decision, not from the wireframe alone.*

### BR-CAN-004: Protected Information

The following information must remain protected until a successful purchase entitlement exists:

- Candidate contact information.
- Full CV.
- Other designated protected profile information.

### BR-CAN-005: Visibility Filtering

Employees whose profiles are not eligible for employer discovery must not appear in ordinary candidate search results.

### BR-CAN-006: Search Response Privacy

Protected information must not be exposed through candidate search or preview API responses, even if the frontend does not display it.

---

## 11. CV Download Rules

### BR-CV-001: Authorized Download

An employer may download a candidate's CV only after obtaining access through a successful purchase entitlement.

### BR-CV-002: Backend Validation

The backend must verify the employer's authorization before issuing a download URL.

### BR-CV-003: Secure File Storage

CV files must be stored securely and must not be publicly accessible by default.

### BR-CV-004: Download History

The platform must record relevant CV download activity.

Download history should identify:

- Employer.
- Candidate.
- CV/document reference and exact CV version.
- Download timestamp.
- Related purchase entitlement.

### BR-CV-005: Download and Purchase Separation

Purchasing a profile and downloading its CV are distinct actions.

A purchase grants access. A download records the actual file-download activity.

### BR-CV-006: Unauthorized Download Prevention

Knowing a file URL or identifier must not be sufficient to download a protected CV.

### BR-CV-007: CV Replacement

When an employee replaces an uploaded CV after an employer purchased the profile, the latest current CV is shown and downloaded (OBR-009). Previous versions remain retained per policy; download logs record the exact version downloaded.

---

## 12. Subadmin and Permission Group Rules

### BR-PER-001: Permission Groups

A permission group is a collection of individual permissions.

### BR-PER-002: Group Creation

Superadmin can create, edit, and manage permission groups.

### BR-PER-003: Permission Assignment

Superadmin can assign one or more permission groups to a Subadmin.

### BR-PER-004: Effective Permissions

A Subadmin's effective access is determined by the permissions granted through their assigned groups.

### BR-PER-005: Restricted Access

A Subadmin must only be able to perform actions explicitly permitted by their assigned permissions.

### BR-PER-006: Permission Enforcement

Permission checks must be enforced by backend APIs and services.

### BR-PER-007: Permission Changes

Changes to a Subadmin's group assignments or permissions must take effect according to the approved authorization model.

### BR-PER-008: Administrative Actions

Important permission changes must be recorded in audit logs.

### BR-PER-009: Granular Configuration Permissions

Configuration permissions should be separated by responsibility.

Examples include:

- `manage_categories`
- `manage_profile_prices`
- `manage_platform_settings`
- `view_orders`
- `view_payments`
- `view_purchases`
- `manage_tickets`
- `assign_tickets`
- `view_audit_logs`

These are indicative identifiers. The final permission catalogue is defined in `docs/ARCHITECTURE.md`.

### BR-PER-010: Superadmin Authority

Superadmin has full administrative authority over the platform.

Superadmin access must not depend on Subadmin permission-group assignments.

---

## 13. Administrative Management Rules

### BR-ADM-001: Category Management

Superadmin can create and manage candidate categories, subcategories, and skills.

Subadmin access must be permission-controlled.

### BR-ADM-002: Employer Management

Superadmin can view and manage employer records.

Subadmin access must be controlled by assigned permissions.

### BR-ADM-003: Employee Management

Superadmin can view and manage employee records.

Subadmin access must be controlled by assigned permissions.

### BR-ADM-004: Order and Payment Management

Administrators with the relevant permissions can view orders, payments, and their status history.

They must not be able to forge a successful payment or create an entitlement outside the verified Razorpay flow.

### BR-ADM-005: Purchase and Download Management

Administrators with the relevant permissions can view purchase and download histories.

### BR-ADM-006: Audit Logs

Superadmin can review important administrative and financial activity.

Subadmin access to audit logs must be permission-controlled.

### BR-ADM-007: Configuration Changes

Administrative changes to prices, categories, platform settings, and permissions must be auditable.

---

## 14. Audit and Logging Rules

### BR-AUD-001: Important Actions

The system must record important actions, including:

- Employer registration.
- CV upload and ML extraction/categorisation result, including model/version and confidence metadata.
- Employee confirmation and any manual correction of extracted details or category.
- Category and price changes.
- Cart-to-order conversion.
- Razorpay order creation.
- Verified payment success/failure/refund.
- Webhook processing and duplicate-event rejection where relevant.
- Purchase entitlement creation.
- Full protected profile access.
- CV downloads.
- Support ticket creation, assignment, replies, and status changes.
- Permission-group changes.
- Subadmin assignments.
- Important account status changes.

### BR-AUD-002: Actor Identification

Audit records should identify the user, administrator, system process, or webhook event responsible for the action.

### BR-AUD-003: Timestamp

Audit records must include an appropriate timestamp.

### BR-AUD-004: Historical Preservation

Important audit records must not be silently altered or deleted through ordinary administrative operations.

### BR-AUD-005: Sensitive Information

Logs must not unnecessarily expose passwords, authentication tokens, Razorpay secrets, CV contents, or protected candidate information.

---

## 15. File Upload Rules

### BR-FILE-001: CV Formats

CV uploads must support:

- PDF
- DOCX

### BR-FILE-002: Support Attachment Formats

If ticket attachments are enabled, they must use an approved allowlist defined in configuration and validated on the backend.

There are no payment-proof uploads in the current model.

### BR-FILE-003: File Size

File-size limits must be configurable through administrative settings.

### BR-FILE-004: Validation

The backend must validate uploaded files, including content type, size, and structural checks. File extensions alone are not sufficient.

### BR-FILE-005: Secure Storage

Uploaded files must be stored securely, with access based on the relevant authorization rules.

---

## 16. Performance and Reliability Rules

### BR-REL-001: Order Accuracy

The displayed order total must match the immutable order and Razorpay order amount in paise.

### BR-REL-002: Payment Reliability

A successful Razorpay payment must create the correct entitlement once.

Duplicate callbacks, failed verification, and concurrent requests must not create duplicate entitlements or grant access without payment.

### BR-REL-003: Transaction Consistency

Order creation, payment state changes, entitlement creation, and audit records must maintain data consistency when failures occur.

### BR-REL-004: Regular Backups

The platform must support regular data backups.

### BR-REL-005: Responsive Application

The application must work on desktop and mobile browsers.

### BR-REL-006: Normal Page Performance

Normal application pages should load quickly under expected usage.

---

## 17. Open Business Decisions

The following business decisions are resolved or still open. Open items must be confirmed before the corresponding behavior is finalized.

Operational tracking, including recommendations and gates, is in `docs/OPEN_QUESTIONS.md` using the same IDs.

| ID | Decision required | Status / why it matters |
|---|---|---|
| OBR-006 | Can a previously purchased candidate profile be accessed again without paying again? | **Resolved (owner):** one-time purchase per employer–candidate pair; lifetime access; no repurchase flow. |
| OBR-008 | Are CV downloads unlimited after purchase? | **Retained in substance:** unlimited downloads after a successful purchase; every download is logged. |
| OBR-009 | What happens when an employee replaces their CV? | **Resolved:** latest CV is always shown/downloaded; exact downloaded version is logged. |
| OBR-014 | What are the refund and cancellation rules? | **Direction retained:** manual, audited ticket workflow; no automatic money movement. Razorpay-specific details are open. |
| OBR-018 | What are the exact candidate visibility options? | **Resolved for now:** follow the SRS; employee-controlled visibility plus employer filters. |
| OBR-021 | Does purchased access expire, or is it permanent while the account is active? | **Resolved (owner):** one-time purchase, lifetime profile access while account is active/not banned; no expiry and no repurchase. |
| OBR-022 | Who sets profile prices, and how do category/subcategory overrides work? | **Resolved (owner):** Superadmin/permitted Subadmins set prices; subcategory price overrides category fallback; no profile-specific manual overrides. |
| OBR-023 | Are Razorpay fees/GST shown to employers, absorbed, or handled another way? | **Resolved (owner):** employer pays cart/order total in INR; Razorpay fees/GST are platform-side settlement costs (client-reference notes in `docs/RAZORPAY.md`), not separate buyer-facing line items. |
| OBR-024 | What evidence and approval rules apply to Razorpay refunds/cancellations? | **Open:** blocks refund workflow details. |
| OBR-025 | May an employee change the ML-suggested category and details? | **Resolved (owner):** yes, within active administrator-configured categories; employee final confirmation is required; no administrator re-approval. Audit the final confirmed values and any model suggestion that was changed. Fine-grained confidence/override UX remains OQ-028. |
| OBR-001–005, 007, 010–013, 015–017, 019–020 | Earlier token, package, QR, manual-payment, approval, and expiry decisions | **Superseded by the pay-as-you-go Razorpay model.** Retained only as history in `docs/OPEN_QUESTIONS.md`. |

---

## 18. Support Ticket Rules (OBR-014, direction accepted; phased implementation)

### BR-TKT-001: Ticket Availability

Authenticated users must be able to create support tickets and view their own tickets.

### BR-TKT-002: Ticket Categories

Tickets must support categories at minimum:

- `refund`
- `cancellation`
- `account_update`
- `bug`
- `complaint`
- `support`
- `other`

### BR-TKT-003: Ticket Statuses

Tickets must support statuses:

- `open`
- `in_review`
- `waiting_on_user`
- `resolved`
- `rejected`
- `closed`

Status transitions must be permission-checked and audited.

### BR-TKT-004: Assignment and Handling

Superadmin and permitted Subadmins can view and manage tickets according to permissions.

Superadmin may assign tickets to permitted staff as allowed by the permission model.

### BR-TKT-005: Messages and Attachments

Ticket messages are append-only records. Internal staff notes must be visible only to authorized staff, not to the ticket owner. Attachments, if enabled, follow the same private-storage and validation rules as other uploads.

### BR-TKT-006: No Automatic Financial Side Effects

Creating or resolving a refund/cancellation ticket must not automatically move money or change entitlements.

Any approved financial correction must be an explicit, audited action linked to the ticket and the relevant order/payment.

### BR-TKT-007: Audit Logging

Ticket creation, assignment, replies, internal notes, status changes, and resolution actions must be audit logged.

### BR-TKT-008: Privacy

Tickets must not expose other users' protected data. Ticket access is limited to the owner and authorized staff.

---

## 19. OTP Email Verification Rules

### BR-OTP-001: OTP Generation and Format

Email OTPs are 6-digit numeric codes generated server-side.

### BR-OTP-002: OTP Hashing

Only the SHA-256 hash of the OTP is stored. The plaintext OTP is never stored, logged, or returned in any API response.

### BR-OTP-003: OTP Expiry

An OTP expires 10 minutes after creation. Expired OTPs cannot be used for verification.

### BR-OTP-004: Single Use

An OTP is single-use. Once used for a successful verification, it cannot be used again.

### BR-OTP-005: Max Attempts

An OTP allows a maximum of 5 verification attempts. After 5 failed attempts, the OTP is rejected.

### BR-OTP-006: Registration Flow

Registration creates an account with `is_active=False`. The account activates only on successful OTP verification via `POST /auth/otp/verify` (purpose=registration). Until verification succeeds, the account cannot sign in.

### BR-OTP-007: Enumeration-Safe Responses

OTP verification failures (missing, wrong, expired, or used OTP) return the same generic error. Registration responses never confirm whether an account exists for a given email.

### BR-OTP-008: Password-Reset Precondition

Password reset requires OTP verification before the password is changed. The password-reset request creates and sends a `password_reset` OTP; the confirm endpoint verifies the OTP (single-use, max 5 attempts) inside a transaction with row locking, then resets the password. If the password write fails, the OTP single-use marking rolls back.

### BR-OTP-009: Audit and Logging

Failed OTP verification is audited (`email_otp.failed`, email + purpose only, never the raw OTP). Email delivery failures are logged (email + purpose only, never the OTP).

### BR-OTP-010: Single Active OTP

Only one unused OTP is active per email+purpose at a time. Creating a new OTP invalidates prior unused OTPs for the same email+purpose.

---

## 20. Admin User Management Rules

### BR-ADM-008: Permission-Based Management

User management (list, detail, ban, reactivate, export, deletion request, group/permission assignment, self-profile) is governed by deny-by-default named permissions. No role gains user-management access without an explicitly granted codename.

### BR-ADM-009: Superadmin Scope

Superadmin holds all permissions by role-based bypass and can manage all users. Superadmin cannot ban, reactivate, export, or delete itself, and cannot request self-service deletion (BR-ADM-009). Superadmin access does not depend on Subadmin permission-group assignments.

### BR-ADM-010: Subadmin Scope

A Subadmin can manage users only within the permissions granted through its assigned permission groups. A Subadmin cannot escalate its own permissions, assign permissions it does not hold, or modify a superadmin's groups/permissions. Group/permission assignment requires the requested permissions to be a subset of the actor's effective permissions and to be members of the permission catalogue. Non-superadmin cannot self-modify. AuditLog read access requires `view_audit_logs`.

### BR-ADM-011: Employee and Employer Scope

Employees and employers can manage only their own account: `GET/PATCH /auth/me/profile`, `GET /auth/me/export-csv`, `POST /auth/me/deletion-request`, `POST /auth/otp/verify` (purpose `account_deletion`), `GET /auth/me/deletion-status`, and `POST /auth/me/deletion-request/cancel`.

### BR-ADM-012: Ban and Reactivate

Ban (`PATCH /api/v1/admin/users/{id}/ban`) and reactivate (`PATCH /api/v1/admin/users/{id}/reactivate`) require `manage_users`. Both actions are audited (`user.banned` / `user.reactivated`).

### BR-ADM-013: CSV Export

CSV export (`GET /api/v1/admin/users/{id}/export-csv`) requires `export_user_data` and is audited (`user.exported`).

### BR-ADM-014: Deletion Request

Self-service deletion uses a 31-day grace period: `POST /auth/me/deletion-request` creates a pending request and sends an `account_deletion` OTP; verifying the OTP schedules hard deletion 31 days out (`deletion_scheduled_at`); the account stays active during grace; `GET /auth/me/deletion-status` reports `none`/`pending`/`scheduled` with `can_cancel`; `POST /auth/me/deletion-request/cancel` cancels. Hard delete is performed by the daily Celery task `apps.accounts.tasks.process_scheduled_deletions` (beat, daily) for users with `deletion_scheduled_at <= now`. Admin-initiated deletion requests remain pending-only. Audit actions: `user.deletion_requested`, `user.deletion_scheduled`, `user.deletion_cancelled`, `user.deletion_completed` (actor=None for completed).

### BR-ADM-015: Dev-Mode Hard Delete

Hard deletion of a user account (`DELETE /api/v1/admin/users/{id}`) is gated by `settings.DEBUG` and available only in development.

### BR-ADM-016: Invitation

Subadmin invitations use a 6-digit email OTP with console email delivery. Invitation verification sets the password and creates/activates the subadmin user and `SubadminProfile`.

### BR-ADM-017: Deny by Default

Permission checks are enforced by backend APIs and services. Deny by default when permissions are missing or ambiguous.

---

## 21. Rule Governance

These business rules define the expected behavior of Twodots.

Implementation must follow these approved rules; unresolved details remain tracked in `docs/OPEN_QUESTIONS.md`.

Changes to financial behavior, profile pricing, Razorpay payment handling, candidate-data access, permissions, or purchase lifecycle require explicit approval.

When a new requirement is introduced:

1. Identify the affected business rules.
2. Determine whether the requirement changes existing behavior.
3. Update this document.
4. Update related project and architecture documentation.
5. Implement the approved change.
6. Add or update tests covering the changed behavior.

Do not silently introduce new business rules through code.
