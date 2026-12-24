# Twodots — Project Overview

**Document:** `docs/PROJECT.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Approved baseline with pay-as-you-go/Razorpay and ML-assisted CV workflow amendments (2026-12-14)
**Product type:** Web-based candidate discovery platform

---

## 1. Product Overview

Twodots is a web platform where employees (candidates) create professional profiles and upload CVs, and employers discover candidates, add profiles to a cart, and purchase access through Razorpay.

The product uses a direct pay-as-you-go model:

- Employers create an account directly. There is no payment or administrator approval step before an employer account becomes usable.
- Candidate profiles are priced individually according to the employee's confirmed category and subcategory.
- The approved ML model scans the uploaded CV, extracts supported information, and suggests a category/subcategory from administrator-configured categories (for example IT, Software Developer, CA, or Law, with subcategories such as WordPress). The employee reviews, can correct details/category, and confirms the final result.
- Employers search eligible candidates, review limited previews, add profiles to a cart, check out, and pay through Razorpay.
- After a successful payment, the employer receives backend-enforced access to the purchased candidate's protected profile information and CV.

The platform has four primary roles:

- Employee
- Employer
- Subadmin
- Superadmin

Each role has its own dashboard and permitted actions. Employer-facing candidate access is based on completed purchases, not a wallet, subscription, or manual payment verification.

---

## 2. Product Goals

The primary goals are to:

1. Provide employees with a place to create and maintain professional profiles.
2. Allow employees to upload CVs and receive ML-assisted extraction plus category suggestions from administrator-configured categories.
3. Require employee review, correction if needed, and final confirmation before profile details or category become effective.
4. Give employers a searchable pool of eligible candidate profiles with privacy-safe previews.
5. Let employers add candidate profiles to a cart and pay for them through Razorpay.
6. Make profile prices administratively configurable by category/subcategory, never hardcoded.
7. Grant protected profile and CV access only after a confirmed, verified payment.
8. Provide administrators with tools to manage users, categories, prices, permissions, orders, and platform activity.
9. Keep all important administrative, payment, purchase, and access activity auditable.
10. Provide a support/ticket workflow for refunds, cancellations, account updates, complaints, and bug reports, with manual audited resolution and no automatic money movement.

---

## 3. User Roles

### 3.1 Employee

An employee represents a candidate looking for employment opportunities or remaining open to better opportunities.

Employees can:

- Register and log in.
- Create and update their professional profile.
- Add skills, education, experience, location, and expected salary.
- Upload a CV in PDF or DOCX format.
- Have the approved ML model scan the CV, extract supported information, and suggest a category/subcategory from the administrator-configured list.
- Review the extracted details and suggested category, manually correct details and category if needed, and give final confirmation.
- Set job-seeking preferences.
- Configure profile visibility.
- View profile completion and CV status.

Employees do not pay to use the platform under the current requirements. The employee's confirmed category/subcategory, suggested by the ML model and correctable by the employee, drives the profile price; model output alone never sets the final price.

### 3.2 Employer

An employer represents a company or recruiter looking for candidates.

Employer accounts are created directly:

1. Employer opens the registration page.
2. Employer submits the required account and company/contact information.
3. The platform creates an active employer account.
4. Employer can immediately sign in and use the employer area, subject only to normal account-status controls such as banning.

There is no pending payment state, no payment-proof upload, and no administrator approval step for account creation.

An employer can:

- Access their employer dashboard and company profile.
- Search candidates using available filters.
- View limited candidate previews.
- See the applicable price for each eligible candidate profile.
- Add candidate profiles to a cart.
- Review and remove cart items.
- Check out and pay the cart total through Razorpay.
- View order, payment, purchase, and download histories.
- Access protected candidate information and download CVs only for profiles covered by a successful purchase entitlement.

An employer must not access protected candidate data merely by knowing a candidate ID, previewing a profile, adding a profile to a cart, or starting checkout. The backend grants access only after payment verification and entitlement creation.

### 3.3 Subadmin

A Subadmin is an administrative user with restricted access.

Subadmin permissions are assigned through permission groups created by the Superadmin.

Depending on assigned permissions, a Subadmin may:

- View assigned administrative sections.
- View employer and employee records.
- Manage categories, subcategories, skills, and profile prices.
- View orders, payments, purchases, and download history.
- Handle support tickets, including refund/cancellation requests.
- Manage permitted users or platform records.
- View permitted logs and histories.

A Subadmin must not gain administrative access simply because they have an administrative account. Every action is permission-gated on the backend.

### 3.4 Superadmin

The Superadmin has full administrative control over the platform.

Superadmin capabilities include:

- Managing employees and employers.
- Managing categories, subcategories, and skills.
- Configuring profile prices by category/subcategory.
- Viewing orders, payments, purchases, and download histories.
- Creating and managing Subadmin accounts.
- Creating permission groups and assigning them to Subadmins.
- Handling support tickets and approved manual, ticket-linked refund/correction records.
- Reviewing administrative activity and audit logs.

---

## 4. Core Product Workflows

### 4.1 Employee Registration and Profile Creation

1. Employee registers for an account.
2. Employee uploads a CV.
3. The approved ML model scans the CV and extracts supported profile information.
4. The model suggests a category/subcategory from the pre-listed categories configured by Superadmin or permitted Subadmins.
5. The extracted details and suggested category are presented to the employee for confirmation.
6. The employee manually changes details and the category if needed, staying within the administrator-configured category list.
7. The employee gives final confirmation; only confirmed details become the profile's effective data.
8. The employee configures visibility and job preferences.

ML output is a suggestion, not an automatic final profile update. The selected pre-trained model is recorded in `docs/OPEN_QUESTIONS.md` (OQ-025); confidence behavior and detailed override UX remain tracked there under OQ-028.

### 4.2 Employer Registration

1. Employer opens the registration page.
2. Employer provides the required account and company/contact information.
3. The platform creates the employer account directly.
4. The employer can sign in and use the employer dashboard immediately.

No QR code, payment screenshot, company-document verification, or administrator approval is part of account creation.

### 4.3 Employee Category and Profile Price

1. Superadmin or a permitted Subadmin maintains the pre-listed categories and subcategories, such as IT, Software Developer, CA, and Law, with subcategories such as WordPress.
2. The approved ML model suggests a category/subcategory from the uploaded CV and extracted information.
3. The employee reviews the suggestion, may change it within the active administrator-configured list, and confirms the final category.
4. Superadmin or a permitted Subadmin (`manage_profile_prices`) configures profile prices by category/subcategory. The most specific active price wins (subcategory price overrides category fallback).
5. The backend resolves the active profile price for the confirmed category/subcategory.
6. The resolved price is shown to employers on eligible candidate profiles.
7. The applicable price is captured with the cart item and again with the order item so historical purchases remain explainable.

ML confidence rules and detailed override/audit UX remain tracked in `docs/OPEN_QUESTIONS.md` (OQ-028). The pre-trained ML baseline is recorded in OQ-025. The client must never compute or authorize the final price; an unconfirmed model suggestion must not be priced.

### 4.4 Candidate Discovery and Cart

1. Employer opens Candidate Search.
2. Employer applies available filters such as skill, category, subcategory, location, and experience.
3. The platform displays matching candidate previews with limited information.
4. Employer opens a preview and sees the applicable profile price.
5. Employer adds the profile to a cart.
6. The backend records the employer, candidate, resolved price, and price version.
7. Employer can review and remove cart items before checkout.

Search and preview responses never include protected contact information or CV files.

### 4.5 Checkout and Razorpay Payment

1. Employer starts checkout from the cart.
2. The backend revalidates cart items, candidate visibility, and current prices.
3. The backend creates an immutable `Order` and `OrderItem` snapshot with the total in integer paise.
4. The backend creates a Razorpay order using that amount and `INR` currency.
5. The browser opens Razorpay Checkout for that order.
6. Employer completes payment in Razorpay.
7. The backend verifies the Checkout response using Razorpay's signature-verification helper.
8. The backend verifies webhook events against the raw request body and the configured webhook secret.
9. A payment is considered successful only after backend verification and the configured capture/confirmation rule are satisfied.
10. Duplicate webhook events or repeated callbacks do not create duplicate orders, payments, or entitlements.
11. The employer sees the resulting order/payment status from the backend.

All payments on the platform use Razorpay. Manual bank transfers, UPI QR screenshots, payment-proof review, and administrator payment approval are not part of the product.

### 4.6 Purchased Access and CV Download

1. After a verified successful payment, the backend creates a purchase entitlement for each paid candidate profile.
2. The employer can then open the full protected candidate profile.
3. The employer can view candidate contact information.
4. The employer can download the candidate's current CV.
5. Every download is logged with the exact CV version.
6. If an employee uploads a newer CV, the latest current CV is shown and downloaded after purchase; previous versions remain retained according to retention policy.

A purchase grants access, while a download is a separate logged action. A successful purchase is one-time and grants lifetime access to that candidate profile for the employer account (no expiry, no repurchase).

### 4.7 Support, Refunds, and Cancellations

Authenticated users can create support tickets for refunds, cancellations, account updates, bugs, complaints, and general support. Tickets are handled manually by permitted staff with full audit history. Creating or resolving a ticket does not automatically move money or change entitlements; any approved correction must be explicit, attributable, and audited.

### 4.8 OTP Email Verification

1. Employee or employer registers for an account.
2. The backend creates the account with `is_active=False` and generates a 6-digit email OTP (SHA-256 hashed, 10-minute expiry, single-use, max 5 attempts). The OTP is sent by email (console backend locally; SMTP in production).
3. The registration response is enumeration-safe: it never confirms whether an account exists and never returns 201.
4. The user submits the OTP to `POST /auth/otp/verify` (purpose=registration).
5. On successful verification, the account is activated (`is_active=True`) and the user can sign in. All failures return the same generic error; after 5 failed attempts the OTP is rejected.

### 4.9 OTP-Before-Password-Reset

1. The user requests a password reset by email.
2. The backend creates and sends a `password_reset` OTP (same 6-digit, SHA-256, 10-minute, single-use, max 5-attempt rules). The response is generic regardless of whether the email exists.
3. The user submits the OTP plus a new password to `POST /auth/password-reset/confirm`.
4. The backend verifies the OTP (single-use, max 5 attempts) inside a transaction with `select_for_update()` on the user row, then resets the password. If the password write fails, the OTP single-use marking rolls back.

### 4.10 Admin User Management

1. **User listing:** A user with `view_users` can list all users with role filtering and search. Responses are enumeration-safe.
2. **User detail:** `GET /api/v1/admin/users/{id}` (read, `view_users`) and `PATCH /api/v1/admin/users/{id}` (update, `manage_users`).
3. **Ban / reactivate:** A user with `manage_users` can ban (`PATCH .../ban`) or reactivate (`PATCH .../reactivate`) a user account. Both actions are audited. Superadmin cannot ban or deactivate itself.
4. **CSV export:** A user with `export_user_data` can export a user's data as CSV (`GET .../export-csv`). The export is audited.
5. **Deletion request (31-day grace):** Any authenticated non-superadmin user can request deletion of their own account (`POST /auth/me/deletion-request`) — sends an `account_deletion` OTP; verifying it (`POST /auth/otp/verify`, purpose `account_deletion`) schedules hard deletion 31 days out (`deletion_scheduled_at`). During grace the account stays active; `GET /auth/me/deletion-status` reports `none`/`pending`/`scheduled` with `can_cancel`; `POST /auth/me/deletion-request/cancel` clears the schedule. Hard delete is performed by the daily Celery task `apps.accounts.tasks.process_scheduled_deletions` (beat, daily) for users with `deletion_scheduled_at <= now`. Admin-initiated deletion requests remain pending-only (`POST /admin/users/{id}/deletion-request`, `request_user_deletion`) and are audited. Superadmin cannot request self-service deletion (BR-ADM-009).
6. **Group / permission assignment:** Superadmin creates permission groups and assigns catalogue permissions to Subadmins. Subadmin access is the union of its assigned group permissions, deny by default. A Subadmin cannot assign permissions it does not hold.
7. **Dev-mode hard delete:** `DELETE /api/v1/admin/users/{id}` is gated by `settings.DEBUG` and available only in development.

Self-profile management (own account only, `IsAuthenticated`):

- `GET/PATCH /auth/me/profile` — view and edit own profile fields.
- `GET /auth/me/export-csv` — export own data.
- `POST /auth/me/deletion-request` — request own account deletion (sends `account_deletion` OTP).
- `POST /auth/otp/verify` (purpose `account_deletion`) — schedule deletion 31 days out.
- `GET /auth/me/deletion-status` — deletion status (`none`/`pending`/`scheduled`, `can_cancel`).
- `POST /auth/me/deletion-request/cancel` — cancel pending/scheduled deletion.

---

## 5. Main Product Modules

| Module | Primary responsibility |
|---|---|
| Authentication | Registration, login, logout, password reset |
| Employee Management | Employee profiles, preferences, visibility |
| CV Management | CV upload, ML-assisted extraction/categorisation, employee review/confirmation, versioning |
| Employer Management | Directly created employer accounts and company profiles |
| Category Management | Categories, subcategories, skills |
| Profile Pricing | Configurable price by category/subcategory |
| Candidate Discovery | Candidate search, filters, privacy-safe previews |
| Cart | Employer-owned candidate cart with backend-resolved prices |
| Checkout and Orders | Immutable order snapshots and order state transitions |
| Razorpay Payments | Razorpay orders, Checkout response verification, webhook verification, payment state |
| Purchase Entitlement | Backend-enforced access to purchased protected profiles |
| CV Download | Authorized downloads and download history |
| Permission Management | Permission groups and Subadmin assignments |
| Administration | User management, orders, prices, configuration |
| Support Tickets | Manual refund/cancellation and support workflow |
| Audit Logging | Important administrative, financial, and access activity |

---

## 6. Product Boundaries

The current product is focused on candidate discovery and paid access to candidate information.

The following are not part of the current scope:

- Job posting and job listing management.
- Candidate job applications.
- Application tracking or ATS workflows.
- Interview scheduling.
- Recruitment pipeline management.
- AI-based candidate ranking or recommendation engines.
- Autonomous ML decisions that bypass employee review and confirmation, or general-purpose career advice.
- Manual QR payment, payment-screenshot proof, or administrator payment approval.
- Subscription packages, token wallets, token ledgers, or token expiry.
- Automated bank/payment reconciliation outside Razorpay's confirmed payment and webhook flow.

These may be considered in future product discussions, but must not be introduced into the current implementation without an explicit scope decision.

---

## 7. Business Model and Configurable Commercial Settings

The business model is pay-as-you-go. Each candidate profile has a price derived from the employee's category/subcategory.

The administrative system must support configuration of the following:

| Configuration | Description |
|---|---|
| Category | Employee classification such as IT, Software Developer, CA, Law |
| Subcategory | More specific classification such as WordPress |
| Skill | Shared master data used for classification and candidate filters |
| Profile price | Active price for a category or subcategory |
| Platform settings | Upload limits, support email, and other approved non-payment settings |
| Razorpay configuration | Credentials and webhook secret supplied through environment/secrets, not source code |

### 7.1 Configuration Authority

- Superadmin has full authority over commercial configuration.
- Subadmin may modify configuration only when granted the corresponding permission.
- Permissions should be granular rather than granting every Subadmin unrestricted configuration access.

Examples of separate permissions:

- `manage_categories`
- `manage_profile_prices`
- `manage_platform_settings`
- `view_orders`
- `view_payments`
- `manage_tickets`

These are indicative identifiers; the final catalogue is defined in `docs/ARCHITECTURE.md`.

### 7.2 Historical Purchase Integrity

Changes to commercial configuration must not silently change historical purchases.

For example:

- A Software Developer profile is priced at ₹1,000.
- An employer adds it to a cart and completes a Razorpay payment of ₹1,000.
- The Superadmin later changes the price to ₹1,500.

The completed order and payment must continue to show ₹1,000 with the category/price version that applied at purchase time. The new price applies only to future carts and orders.

### 7.3 Razorpay Operational Notes

The following notes are preserved from `docs/RAZORPAY.md` as client-reference context (not buyer-facing app rules):

- Razorpay fees: 2% per transaction.
- GST: 18% of that 2% fee.
- Platform charges: ₹0.
- Maintenance charges: ₹0.
- GST applies only if Twodots is registered, or can register, as an individual business.
- Proof of address and bank details are required for Razorpay onboarding.

The employer-facing payable amount is the cart/order total (sum of backend-resolved profile prices) in INR. Razorpay transaction fees/GST are platform-side settlement costs and are not added as separate buyer-facing line items. The app must not invent or hardcode fee deductions in checkout totals.

---

## 8. Product and Technical Constraints

### Product constraints

- Employer accounts are created directly without payment or administrator approval.
- All payments are made through Razorpay.
- Candidate profile information and CVs are protected until a successful purchase entitlement exists.
- Subadmin access is permission-group based.
- Category and profile prices are administratively configurable.
- Important administrative, payment, purchase, and access actions must be logged.
- CV uploads support PDF and DOCX.
- Support attachments, if enabled, follow the same private-storage rules as other uploads.
- File-size limits must be configurable through administrative settings.

### Technical constraints

- The product is a responsive web application for desktop and mobile browsers.
- All money is represented as integer paise; currency is `INR`.
- Razorpay Checkout responses and webhooks must be verified on the backend.
- Razorpay `key_secret` and webhook secret must never be sent to the browser or committed to source.
- Payment and entitlement operations must be idempotent and transactional.
- Authorization must be enforced by the backend, not only by the frontend.
- Protected files are stored privately and served only through authorized presigned URLs.
- Historical order, payment, and purchase records must not change when prices change.
- ML extraction/categorisation output is advisory; employee confirmation is required before profile data or price-relevant category becomes effective.
- The selected pre-trained model/version and resume-data handling must follow the approved privacy and configuration rules.

The existing repository contains a React and Django scaffold. This describes the current starting point; detailed technology decisions are recorded in `docs/ARCHITECTURE.md`.

---

## 9. Product Success Criteria

The product should be considered functionally successful when:

1. Employees can register, maintain profiles, and upload CVs.
2. The approved ML model extracts CV information and suggests a category from administrator-configured categories; employees can review, correct, and confirm the details.
3. Only the employee-confirmed category/subcategory drives backend price resolution; unconfirmed suggestions never set a price.
4. Employers can create accounts directly and sign in without administrator approval.
5. Employers can search and filter candidate profiles.
6. Preview responses expose only approved limited fields.
7. Employers can add eligible profiles to a cart and see backend-resolved prices.
8. Employers can check out and pay the cart total through Razorpay.
9. Backend verification of Checkout responses and webhooks prevents fake or duplicate success.
10. Successful payments create purchase entitlements exactly once.
11. Employers can access protected contact information and download CVs only for purchased profiles.
12. Every download is logged with the exact CV version.
13. Price changes do not alter historical orders, payments, or purchases.
14. Superadmins can manage categories, prices, users, permissions, orders, and audit history.
15. Subadmins can modify only what their permission groups allow.
16. Refund/cancellation tickets are handled manually with a complete audit trail.
17. The application works on desktop and mobile browsers.

---

## 10. Open Decisions

The following details must be finalized before or during detailed implementation:

- ML confidence thresholds, low-confidence UX, and detailed override/audit behavior (OQ-028).
- Exact CV extraction fields and supported document limitations (OQ-011).
- Razorpay capture mode and operational payment status mapping (OQ-026).
- Razorpay KYC/onboarding handling for GST registration, proof of address, and bank details (OQ-027).
- Refund/cancellation decision rules and evidence requirements (OBR-024).
- File-size limits and retention rules (OQ-014, OQ-013).
- Whether account deletion or data export is required (OQ-020).

All open decisions are tracked in `docs/OPEN_QUESTIONS.md`. Undecided behavior must not be invented in code.

The UX specification for these workflows is the hi-fi prototype in `docs/design/pages/` (tokens in `docs/design/DESIGN_SYSTEM.md`, patterns in `docs/design/SAAS_UI_POLICY.md`, inventory in `docs/design/WIREFRAME_GUIDE.md`). The prototype is **not** implemented code: the React client is still the Vite starter. Where the prototype shows interim behaviour for an open decision (e.g. anonymous preview labels for OQ-016, no ML confidence score for OQ-028), the open question — not the wireframe — decides the final behaviour. Proposed simplifications, missing screens, and plain-language fixes are recorded in `docs/design/design-suggestion.md`; that file changes no prototype page by itself.

---

## 11. Scope Governance

This document defines the current product understanding and scope.

If a requirement conflicts with this document, the conflict must be identified rather than silently resolved by implementation.

Changes to business workflows, financial rules, candidate-data access, user permissions, or product scope require explicit review and approval.

The technical implementation must follow the approved product behavior, not redefine it.
