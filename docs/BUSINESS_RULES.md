# Twodots — Business Rules

**Document:** `docs/BUSINESS_RULES.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Draft for approval

---

## 1. Purpose

This document defines the business rules governing the Twodots platform.

It establishes how registration, payment verification, subscription plans, token allocation, candidate discovery, profile unlocking, CV downloads, permissions, and administrative operations must behave.

These rules are authoritative for implementation once approved.

If an implementation requirement conflicts with an approved business rule, the conflict must be identified and resolved before implementation.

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

Important administrative, payment, subscription, and token-related actions must be recorded in audit logs.

### BR-GEN-004: Data Integrity

The platform must preserve the correctness of:

- Employer account status.
- Payment verification status.
- Subscription information.
- Token balances.
- Token transaction history.
- Candidate unlock records.
- CV download history.
- Administrative activity.

### BR-GEN-005: Configurable Commercial Values

Commercial values must be configurable through the administrative system.

They must not be hardcoded into frontend or backend business logic.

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
- Expected salary.
- Professional summary.
- Other approved profile fields.

### BR-EMP-003: CV Upload

Employees can upload CVs in PDF or DOCX format.

The system must validate the uploaded file's type and size.

### BR-EMP-004: CV Auto-Fill

The system may extract supported information from an uploaded CV and use it to populate profile fields.

Extracted information must be shown to the employee for review.

The employee must be able to correct the extracted information before saving it.

### BR-EMP-005: Job Preferences

Employees can configure their job-seeking status:

- Looking for opportunities.
- Open to better opportunities.
- Not looking for opportunities.

### BR-EMP-006: Profile Visibility

Employees can configure their profile visibility using the options supported by the platform.

Only profiles eligible for discovery should appear in employer search results.

The exact visibility options and their effects require final confirmation.

### BR-EMP-007: Candidate Information Protection

Employee CVs and protected contact information must not be exposed to employers without the required authorization and successful profile unlock.

---

## 4. Employer Registration Rules

### BR-ER-001: Registration Request

An employer submits a registration request by providing the required company and contact information.

Submitting the form does not immediately create an active employer account.

### BR-ER-002: Pending Registration

After submission, the platform creates a pending employer registration/payment request.

The employer's registration status must be Pending until an authorized administrator processes the request.

### BR-ER-003: Payment QR Display

The platform displays the payment QR image configured by the administration.

The QR image may represent a UPI payment destination.

The platform must use the currently configured QR image and payment instructions when presenting payment details.

### BR-ER-004: External Payment

The employer makes payment outside the Twodots platform using the displayed QR code.

The platform does not automatically confirm the payment.

### BR-ER-005: Payment Proof Submission

The employer must submit a payment screenshot as proof.

A transaction reference may also be required.

Accepted payment-proof formats are JPG and PNG.

### BR-ER-006: Pending Status During Verification

The employer registration remains Pending while payment verification is in progress.

The employer must not be treated as an approved, active employer during this period.

### BR-ER-007: No Premature Account Activation

An employer must not receive an active employer account or token allocation before the registration request has been approved.

### BR-ER-008: Registration Status

The registration/payment request must support at least these statuses:

- Pending
- Approved
- Rejected

The status must accurately represent the administrative decision.

### BR-ER-009: Rejected Registration

If an authorized administrator rejects a request, a rejection reason must be recorded.

The employer must be able to see the rejection status and appropriate reason.

Whether rejected requests can be edited or resubmitted remains an open decision.

---

## 5. Payment Verification Rules

### BR-PAY-001: Manual Verification

Payment verification is manual.

An authorized Subadmin or Superadmin must verify the payment before approving the employer registration.

### BR-PAY-002: Verification Evidence

The administrator must review the relevant information:

- Employer registration details.
- Selected subscription/package.
- Submitted payment screenshot.
- Transaction reference, if available.
- Payment information in their own payment records.

### BR-PAY-003: Screenshot Is Not Automatic Confirmation

Uploading a screenshot must not automatically approve a payment.

A screenshot is evidence submitted for administrative verification.

### BR-PAY-004: Authorized Approval

Only an administrator with the relevant permission may approve or reject a payment request.

### BR-PAY-005: Approval Consequences

When a payment request is approved:

1. The employer registration is approved.
2. The employer account is created or activated.
3. The approved subscription/package is associated with the employer.
4. The appropriate tokens are credited.
5. The approval is recorded in the audit history.

### BR-PAY-006: Rejection Consequences

When a payment request is rejected:

1. The request status becomes Rejected.
2. A rejection reason is recorded.
3. The employer does not receive tokens.
4. The request remains available for administrative history and review.

### BR-PAY-007: Duplicate Approval Prevention

The same payment request must not result in multiple employer activations or duplicate token credits.

### BR-PAY-008: Atomic Approval

Employer activation, subscription association, and initial token credit must be processed consistently.

If the operation fails, the system must not leave the request in a partially approved financial state.

### BR-PAY-009: Approval Audit

The system must record:

- Payment request.
- Administrator responsible.
- Approval or rejection decision.
- Decision timestamp.
- Rejection reason, when applicable.
- Relevant token-credit transaction, when approved.

### BR-PAY-010: Payment Record Preservation

Payment screenshots, transaction references, verification decisions, and related records must remain available according to the platform's retention rules.

---

## 6. Subscription and Package Rules

### BR-SUB-001: Administrative Package Management

Superadmin must be able to create, edit, activate, deactivate, and manage subscription/package plans.

Subadmins may perform these operations only when granted the corresponding permissions.

### BR-SUB-002: Configurable Package Fields

A package may contain:

- Package name.
- Description.
- Price.
- Included token amount.
- Validity period.
- Active/inactive status.
- Other approved configuration fields.

### BR-SUB-003: Configurable Pricing

Package prices must be configurable through the administrative system.

No package price should be hardcoded into application logic.

### BR-SUB-004: Configurable Token Allocation

The number of tokens included in each package must be configurable.

No package token allocation should be hardcoded into application logic.

### BR-SUB-005: Configurable Validity

Package validity must be configurable by an authorized administrator.

The exact expiry behavior must follow the approved subscription and token-expiry policy.

### BR-SUB-006: Active Packages

Only packages marked as active should be available for new employer purchases.

### BR-SUB-007: Package Association

After payment approval, the employer must be associated with the package selected for that payment request.

### BR-SUB-008: Historical Package Preservation

Changing a package's price, name, token allocation, or validity must not silently modify previously approved purchases.

Historical purchase records must preserve the applicable purchase details.

### BR-SUB-009: Package Configuration Authorization

Only Superadmin or Subadmins with the relevant permissions may modify package configuration.

### BR-SUB-010: Package Purchase Integrity

The package details used for a pending payment request must remain identifiable when the request is reviewed and approved.

Whether a pending request retains a complete snapshot of package configuration or follows updated package settings requires an explicit policy decision.

---

## 7. QR Code and Payment Configuration Rules

### BR-QR-001: QR Configuration

Superadmin must be able to upload and manage the payment QR image.

The image may be a UPI QR code.

### BR-QR-002: Payment Instructions

Superadmin must be able to configure the payment instructions displayed to employers.

### BR-QR-003: Subadmin Authorization

Subadmins may change the payment QR image or payment instructions only when granted the corresponding permissions.

### BR-QR-004: QR Image Validation

Uploaded QR images must be validated for supported file type and size.

### BR-QR-005: Configuration History

Changes to payment QR images and payment instructions should be auditable.

### BR-QR-006: QR Configuration Changes

Changing the current QR configuration must not silently rewrite payment information already submitted by employers.

The exact behavior for requests that are pending during a QR change must be finalized.

---

## 8. Token Management Rules

### BR-TOK-001: Initial Token Credit

Tokens must be credited only after successful employer payment verification and approval.

### BR-TOK-002: Configurable Token Amount

The token amount included in each subscription/package must be configurable through the administrative system.

### BR-TOK-003: Configurable Unlock Cost

The token cost required to unlock a candidate profile must be configurable.

### BR-TOK-004: Token Balance

The employer dashboard must display the employer's current available token balance.

### BR-TOK-005: Token Credit History

Every token credit must create a corresponding transaction record.

The transaction should identify:

- Employer.
- Token amount.
- Transaction type.
- Source or reason.
- Related payment or administrative reference.
- Timestamp.

### BR-TOK-006: Token Debit History

Every token deduction must create a corresponding transaction record.

The transaction should identify:

- Employer.
- Token amount.
- Transaction type.
- Candidate profile associated with the unlock.
- Related unlock reference.
- Timestamp.

### BR-TOK-007: Insufficient Balance

If the employer does not have enough tokens, the unlock operation must be blocked.

### BR-TOK-008: No Negative Balance

An employer must never have a negative token balance.

### BR-TOK-009: Duplicate Credit Prevention

The same payment approval must not credit tokens more than once.

### BR-TOK-010: Transaction Integrity

Token credits and debits must be recorded reliably.

A token balance update and its corresponding transaction record must not become inconsistent.

### BR-TOK-011: Manual Token Adjustments

Superadmin may manually increase or decrease an employer's token balance.

Every manual adjustment must include a reason and be recorded in the audit history.

Subadmin access to manual token adjustments must be permission-controlled.

### BR-TOK-012: Historical Transaction Preservation

Token transaction records must not be silently deleted or rewritten.

Corrections must preserve an auditable history.

### BR-TOK-013: Token Expiry

Token expiry and unused-token handling must follow an explicitly approved policy.

Until that policy is finalized, the implementation must not invent an expiry rule.

---

## 9. Candidate Discovery Rules

### BR-CAN-001: Candidate Search

Approved employers must be able to search eligible employee profiles.

### BR-CAN-002: Search Filters

Candidate search should support filters such as:

- Skill or keyword.
- Category.
- Location.
- Experience.

Additional filters may be introduced after product approval.

### BR-CAN-003: Limited Candidate Preview

Before unlocking a profile, employers may view a limited candidate preview.

### BR-CAN-004: Protected Information

The following information must remain protected until a successful unlock:

- Candidate contact information.
- Full CV.
- Other designated protected profile information.

### BR-CAN-005: Visibility Filtering

Employees whose profiles are not eligible for employer discovery must not appear in ordinary candidate search results.

### BR-CAN-006: Search Response Privacy

Protected information must not be exposed through candidate search API responses, even if the frontend does not display it.

---

## 10. Candidate Profile Unlocking Rules

### BR-UNL-001: Unlock Requirement

An employer must perform an unlock action to access the complete protected candidate profile.

### BR-UNL-002: Configurable Unlock Cost

The number of tokens required for an unlock must be configurable through the administrative system.

### BR-UNL-003: Unlock Confirmation

The employer must be shown the applicable token cost before confirming an unlock.

### BR-UNL-004: Balance Validation

Before unlocking a candidate profile, the backend must verify that the employer has sufficient available tokens.

### BR-UNL-005: Token Deduction

A successful unlock must deduct the applicable token amount.

### BR-UNL-006: Unlock Authorization

Only the employer who successfully unlocked a candidate profile may access the protected information granted by that unlock, subject to the approved access policy.

### BR-UNL-007: Unlock Record

A successful unlock must create a record containing:

- Employer.
- Candidate.
- Token amount deducted.
- Applicable unlock cost.
- Timestamp.
- Related token transaction.

### BR-UNL-008: Insufficient Tokens

If the employer has insufficient tokens, the unlock must fail without deducting any tokens.

### BR-UNL-009: Concurrent Unlock Safety

Concurrent unlock requests must not allow the employer to spend more tokens than are available.

### BR-UNL-010: Repeated Unlock Behavior

Whether a previously unlocked candidate can be accessed again without another token deduction must follow an explicitly approved policy.

### BR-UNL-011: Unlock Cost Changes

Changes to the configured unlock cost must apply according to the approved pricing policy.

Historical unlock transactions must preserve the actual amount deducted.

---

## 11. CV Download Rules

### BR-CV-001: Authorized Download

An employer may download a candidate's CV only after obtaining the required access through a successful unlock.

### BR-CV-002: Backend Validation

The backend must verify the employer's authorization before serving a CV file.

### BR-CV-003: Secure File Storage

CV files must be stored securely and must not be publicly accessible by default.

### BR-CV-004: Download History

The platform must record relevant CV download activity.

Download history should identify:

- Employer.
- Candidate.
- CV or document reference.
- Download timestamp.
- Related unlock record.

### BR-CV-005: Download and Unlock Separation

Unlocking a candidate profile and downloading its CV are distinct actions.

An unlock grants the approved access. A download records the actual file-download activity.

### BR-CV-006: Unauthorized Download Prevention

Knowing a file URL or identifier must not be sufficient to download a protected CV.

### BR-CV-007: CV Replacement

The exact behavior when an employee replaces an uploaded CV after an employer has unlocked the profile requires an explicit policy decision.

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

- `manage_payment_qr`
- `manage_payment_instructions`
- `manage_subscription_plans`
- `manage_subscription_pricing`
- `manage_token_allocation`
- `manage_token_pricing`
- `manage_package_validity`
- `approve_employer_requests`
- `reject_employer_requests`
- `manage_token_adjustments`
- `view_audit_logs`

These are illustrative identifiers. The final permission catalogue must be defined during implementation planning and architecture design.

### BR-PER-010: Superadmin Authority

Superadmin has full administrative authority over the platform.

Superadmin access must not depend on Subadmin permission-group assignments.

---

## 13. Administrative Management Rules

### BR-ADM-001: Category Management

Superadmin can create and manage candidate categories and subcategories.

Subadmin access to category management must be permission-controlled.

### BR-ADM-002: Employer Management

Superadmin can view and manage employer records.

Subadmin access must be controlled by assigned permissions.

### BR-ADM-003: Employee Management

Superadmin can view and manage employee records.

Subadmin access must be controlled by assigned permissions.

### BR-ADM-004: Payment Management

Administrators with the relevant permissions can review payment requests and payment history.

### BR-ADM-005: Token Management

Administrators with the relevant permissions can view token balances and transaction history.

Manual token adjustments must always record a reason.

### BR-ADM-006: Audit Logs

Superadmin can review important administrative and financial activity.

Subadmin access to audit logs must be permission-controlled.

### BR-ADM-007: Configuration Changes

Administrative changes to commercial settings, payment configuration, and permissions must be auditable.

---

## 14. Audit and Logging Rules

### BR-AUD-001: Important Actions

The system must record important actions, including:

- Employer registration approval and rejection.
- Payment verification.
- Token credits.
- Token debits.
- Manual token adjustments.
- Subscription/package changes.
- Payment QR changes.
- Payment instruction changes.
- Permission-group changes.
- Subadmin assignments.
- Candidate unlocks.
- CV downloads.
- Important account status changes.

### BR-AUD-002: Actor Identification

Audit records should identify the user or administrator responsible for the action.

### BR-AUD-003: Timestamp

Audit records must include an appropriate timestamp.

### BR-AUD-004: Historical Preservation

Important audit records must not be silently altered or deleted through ordinary administrative operations.

### BR-AUD-005: Sensitive Information

Logs must not unnecessarily expose passwords, authentication tokens, or private candidate information.

---

## 15. File Upload Rules

### BR-FILE-001: CV Formats

CV uploads must support:

- PDF
- DOCX

### BR-FILE-002: Payment Proof Formats

Payment screenshots must support:

- JPG
- PNG

### BR-FILE-003: File Size

File-size limits must be configurable through administrative settings.

### BR-FILE-004: Validation

The backend must validate uploaded files.

### BR-FILE-005: Secure Storage

Uploaded files must be stored securely, with access based on the relevant authorization rules.

---

## 16. Performance and Reliability Rules

### BR-REL-001: Token Accuracy

The displayed token balance must accurately reflect the employer's available tokens.

### BR-REL-002: Approval Reliability

Payment approval must not result in duplicate token credits.

### BR-REL-003: Transaction Consistency

Token and payment operations must maintain data consistency even when failures occur.

### BR-REL-004: Regular Backups

The platform must support regular data backups.

### BR-REL-005: Responsive Application

The application must work on desktop and mobile browsers.

### BR-REL-006: Normal Page Performance

Normal application pages should load quickly under expected usage.

---

## 17. Open Business Decisions

The following decisions are intentionally unresolved. They must be confirmed before the corresponding behavior is finalized.

These decisions are tracked operationally — with recommendations, blocking phases, and resolution status — in `docs/OPEN_QUESTIONS.md` (same IDs).

| ID | Decision required | Why it matters |
|---|---|---|
| OBR-001 | Can rejected employer requests be resubmitted? | Determines registration lifecycle |
| OBR-002 | Can employers edit registration details while Pending? | Determines request-editing permissions |
| OBR-003 | Is the subscription selected before or during registration? | Determines registration and payment flow |
| OBR-004 | Does a pending request retain its original QR configuration? | Prevents payment instruction ambiguity |
| OBR-005 | Does a pending request retain a snapshot of its package price and tokens? | Preserves purchase accuracy |
| OBR-006 | Can a previously unlocked candidate be accessed again without paying again? | Determines repeat-unlock behavior |
| OBR-007 | Does candidate access expire? | Determines access-control lifecycle |
| OBR-008 | Are CV downloads unlimited after unlocking? | Determines download restrictions |
| OBR-009 | What happens when an employee replaces their CV? | Determines previously unlocked access |
| OBR-010 | Do tokens expire? | Determines token validity |
| OBR-011 | Do unused tokens carry forward on renewal? | Determines subscription renewal behavior |
| OBR-012 | Can an employer purchase another package while one is active? | Determines multiple-package behavior |
| OBR-013 | Can an employer renew before expiry? | Determines renewal workflow |
| OBR-014 | What are the refund and cancellation rules? | Determines financial handling |
| OBR-015 | Does a rejected payment require a new request or allow resubmission? | Determines payment lifecycle |
| OBR-016 | Are manual token adjustments permitted for Subadmins? | Determines permission scope |
| OBR-017 | Does an administrator need to provide a verification note when approving payment? | Improves payment auditability |
| OBR-018 | What are the exact candidate visibility options? | Determines discovery eligibility |
| OBR-019 | What happens to employer access when a subscription expires? | Determines account and unlock behavior |
| OBR-020 | Can administrators change unlock pricing while employers have active packages? | Determines pricing consistency |

---

## 18. Rule Governance

These business rules define the expected behavior of Twodots.

Implementation must follow these rules after approval.

Changes to financial behavior, token allocation, payment verification, candidate-data access, permissions, or subscription lifecycle require explicit approval.

When a new requirement is introduced:

1. Identify the affected business rules.
2. Determine whether the requirement changes existing behavior.
3. Update this document.
4. Update related project and architecture documentation.
5. Implement the approved change.
6. Add or update tests covering the changed behavior.

Do not silently introduce new business rules through code.