# Twodots — Project Overview

**Document:** `docs/PROJECT.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Draft for approval  
**Product type:** Web-based recruitment and candidate discovery platform

---

## 1. Product Overview

Twodots is a web platform that allows employees (candidates) to create professional profiles and upload their CVs, while employers can discover candidates, search their profiles, and unlock their complete profiles and contact information using tokens.

The platform uses a manually verified payment and employer approval process.

An employer submits a registration request and is shown a payment QR code configured by the Superadmin. The employer makes the payment outside the platform and submits a screenshot as payment proof.

The employer's registration remains pending while an authorized Subadmin verifies the payment against their own payment records.

Only after successful verification and approval is the employer account created or activated. The corresponding package tokens are then credited to the employer account.

Employers can use these tokens to unlock candidate profiles and access protected information, including CV downloads.

The platform has four primary user roles:

- Employee
- Employer
- Subadmin
- Superadmin

Each role has its own dashboard and permitted actions.

## 2. Product Goals

The primary goals are to:

1. Provide employees with a place to create and maintain professional profiles.
2. Allow employees to upload CVs and use basic CV-based profile auto-fill.
3. Give employers a searchable pool of candidate profiles.
4. Allow employers to spend tokens to unlock complete candidate profiles, contact details, and CV downloads.
5. Provide a controlled employer registration and manual payment verification process.
6. Allow administrators to configure QR payment information, subscription plans, pricing, token allocations, and other commercial settings.
7. Provide administrators with tools to manage users, packages, categories, permissions, and platform activity.
8. Ensure candidate information and platform operations are protected through appropriate access controls and audit records.

## 3. User Roles

### 3.1 Employee

An employee represents a candidate looking for employment opportunities or remaining open to better opportunities.

Employees can:

- Register and log in.
- Create and update their professional profile.
- Add skills, education, experience, location, and expected salary.
- Upload a CV in PDF or DOCX format.
- Review extracted CV information before saving it.
- Set job-seeking preferences.
- Configure profile visibility.
- View profile completion and CV status.

Employees do not purchase tokens or pay to use the platform under the current requirements.

### 3.2 Employer

An employer represents a company or recruiter looking for candidates.

The employer journey has two stages: registration/payment approval and use of the platform.

#### Before approval

An employer can:

- Submit a registration request.
- Provide company and registration information.
- View the payment QR code configured by the administration.
- Make payment outside the platform.
- Upload payment proof.
- Submit a transaction reference if required.
- See the registration/payment status as Pending.

The employer does not yet have an active employer account.

#### After approval

An employer can:

- Access their employer account and dashboard.
- View their company profile.
- View their approved subscription/package.
- View their token balance.
- Search candidates using available filters.
- View limited candidate previews.
- Select a candidate profile to unlock.
- Spend tokens to access the complete candidate profile and protected information.
- View candidate contact information.
- Download the candidate's CV.
- View download history and token transaction history.

An employer must not access the active employer dashboard or protected candidate information before the registration request has been approved and the account has been created or activated.

### 3.3 Subadmin

A Subadmin is an administrative user with restricted access.

Subadmin permissions are assigned through permission groups created by the Superadmin.

Depending on assigned permissions, a Subadmin may:

- View assigned administrative sections.
- Review pending employer registration requests.
- Review employer details and submitted payment screenshots.
- Verify payments against their own payment records.
- Approve or reject employer registration requests.
- Manage subscription/package configurations if permitted.
- Change payment QR information if permitted.
- Manage token-related configuration if permitted.
- Manage other permitted users or platform records.
- View permitted logs and histories.

A Subadmin must not gain unrestricted administrative access simply because they have an administrative account.

### 3.4 Superadmin

The Superadmin has full administrative control over the platform.

Superadmin capabilities include:

- Managing employees and employers.
- Managing categories and subcategories.
- Creating and managing subscription plans/packages.
- Configuring package prices.
- Configuring tokens included in each package.
- Configuring token costs for candidate profile unlocking.
- Configuring package validity and applicable expiry settings.
- Uploading and managing the payment QR image.
- Managing payment instructions.
- Creating and managing Subadmin accounts.
- Creating permission groups and assigning them to Subadmins.
- Reviewing payment requests and histories.
- Viewing token and download histories.
- Performing manual token adjustments with a recorded reason.
- Reviewing administrative activity and audit logs.

## 4. Core Product Workflows

### 4.1 Employee Registration and Profile Creation

1. Employee registers for an account.
2. Employee completes their profile.
3. Employee uploads a CV.
4. The system extracts supported information from the CV.
5. Extracted information is presented for review.
6. Employee verifies and edits the information.
7. Employee saves the profile and configures visibility and job preferences.

CV extraction is intended to be basic document parsing and field extraction. Heavy AI-based processing is not a current product requirement.

### 4.2 Employer Registration and Payment Approval

This is a two-stage process. Submitting a registration form does not immediately create an active employer account.

1. Employer opens the registration page.
2. Employer submits the required registration and company information.
3. The platform creates a pending registration/payment request.
4. The platform displays the payment QR image configured by the Superadmin. This may be an uploaded UPI QR image.
5. Employer makes payment externally using the displayed QR code.
6. Employer submits the payment screenshot as proof.
7. Employer may also submit a transaction reference if required.
8. The registration request remains in Pending status.
9. An authorized Subadmin opens the pending request.
10. The Subadmin reviews the submitted screenshot and verifies the payment against their own payment records.
11. The Subadmin approves or rejects the request.
12. If rejected, the request must retain the rejection reason and status.
13. If approved, the employer account is created or activated.
14. The selected subscription/package is associated with the employer account.
15. The corresponding package tokens are credited to the employer account.
16. The employer can now log in and use the employer dashboard.

**Important:** The pending registration request and the active employer account are separate lifecycle states. A submitted registration form must not be treated as an approved employer account.

### 4.3 Payment Verification

1. An authorized Subadmin opens a pending employer request.
2. The Subadmin reviews the employer details, selected package, submitted payment screenshot, and transaction reference.
3. The Subadmin verifies the payment against their own payment records.
4. The Subadmin approves or rejects the request.
5. A rejection must include a reason.
6. Approval must create or activate the employer account and credit the correct tokens exactly once.
7. The approval and token-credit operations must be recorded in the platform's administrative and financial records.

### 4.4 Candidate Discovery and Profile Unlocking

1. Approved employer logs in.
2. Employer opens Candidate Search.
3. Employer applies available filters, such as skills, category, location, and experience.
4. The platform displays matching candidate previews with limited information.
5. Employer selects a candidate profile.
6. The platform displays the token cost required to unlock the complete profile.
7. Employer confirms the unlock action.
8. The system checks the employer's available token balance.
9. If sufficient tokens are available, the system deducts the required tokens.
10. The complete candidate profile and protected information become accessible to the employer.
11. Employer can view the candidate's contact information.
12. Employer can download the candidate's CV.
13. The unlock and download activities are recorded in the relevant histories.

If the employer does not have enough tokens, the unlock operation must be blocked.

A successful unlock and a CV download are related but distinct actions: unlocking grants access, while downloading is an action performed using that access.

## 5. Main Product Modules

| Module | Primary responsibility |
|---|---|
| Authentication | Registration, login, logout, password reset |
| Employee Management | Employee profiles, preferences, visibility |
| CV Management | CV upload, parsing, extracted-field review |
| Employer Registration | Registration requests and pending status |
| Employer Management | Approved employer accounts and company profiles |
| Payment Configuration | QR image and payment instructions |
| Payment Management | Payment proof uploads and manual verification |
| Subscription Management | Plans, prices, included tokens, validity |
| Candidate Discovery | Candidate search, filters, previews |
| Candidate Unlocking | Token deduction and protected-profile access |
| CV Download | Authorized candidate CV downloads |
| Token Management | Token balance, credits, debits, history |
| Category Management | Categories and subcategories |
| Permission Management | Permission groups and Subadmin assignments |
| Administration | User management and platform configuration |
| Audit Logging | Important administrative and financial activity |

## 6. Product Boundaries

The current product is focused on candidate discovery and controlled access to candidate information.

The following are not part of the currently defined scope:

- Job posting and job listing management.
- Candidate job applications.
- Application tracking or ATS workflows.
- Interview scheduling.
- Recruitment pipeline management.
- Automated payment gateway integration.
- Automated bank or payment reconciliation.
- AI-based candidate ranking or recommendation engines.
- Heavy AI-based CV understanding or career analysis.

These may be considered in future product discussions, but must not be introduced into the current implementation without an explicit scope decision.

## 7. Business Model and Configurable Commercial Settings

The current business model is based on subscription/package plans and token-based candidate access.

The administrative system must support configuration of the following:

| Configuration | Description |
|---|---|
| Payment QR image | QR image displayed to employers for external payment |
| Payment instructions | Instructions shown alongside the QR image |
| Plan name | Name of the subscription/package |
| Plan price | Amount payable for the plan |
| Included tokens | Number of tokens credited after approval |
| Unlock token cost | Number of tokens required to unlock a candidate profile |
| Plan validity | Duration for which the plan is valid |
| Expiry settings | Applicable rules governing package/token expiry |

### 7.1 Configuration Authority

- Superadmin has full authority over commercial configuration.
- Subadmin may modify configuration only when granted the corresponding permission.
- Permissions should be granular rather than granting every Subadmin unrestricted configuration access.

Examples of separate permissions:

- `manage_payment_qr`
- `manage_payment_instructions`
- `manage_subscription_plans`
- `manage_subscription_pricing`
- `manage_token_allocation`
- `manage_token_pricing`
- `manage_package_validity`

These are illustrative permission identifiers; the final permission catalogue will be defined in the business rules and architecture documents.

### 7.2 Historical Purchase Integrity

Changes to commercial configuration must not silently change historical purchases.

For example:

- A plan originally costs ₹1,000 and includes 100 tokens.
- An employer purchases that plan and receives 100 tokens after approval.
- The Superadmin later changes the plan price to ₹1,500 and the token allocation to 150.

The previous purchase must retain its original price, package details, and credited token amount. The new configuration applies to future purchases.

The implementation must preserve sufficient purchase and configuration history to explain how each employer was charged and credited.

The exact historical snapshot and versioning mechanism will be defined in the architecture and business rules documents.

### 7.3 Business Model Clarifications

The following commercial details remain configurable or require confirmation:

- Actual plan names and prices.
- Token allocations for each plan.
- Token cost per candidate unlock.
- Plan validity and token expiry behavior.
- Refund and cancellation rules.
- Whether plan renewals are allowed before expiry.
- Whether multiple active purchases can coexist.

No example price or token amount in documentation should be treated as fixed unless explicitly approved.

## 8. Product and Technical Constraints

### Product constraints

- Employer registration requires manual approval.
- Payment verification is manual.
- A pending employer registration is not an active employer account.
- Candidate profile information and CVs are protected until unlock.
- Subadmin access is permission-group based.
- Payment QR images and commercial settings are administratively configurable.
- Important administrative actions must be logged.
- CV uploads support PDF and DOCX.
- Payment proof uploads support JPG and PNG.
- File-size limits must be configurable through administrative settings.

### Technical constraints

- The product is a responsive web application.
- It must work on desktop and mobile browsers.
- File uploads must be handled securely.
- Token balances and transactions must remain consistent.
- Employer approval and token credit must not be processed more than once for the same request.
- Unlocking must validate token balance and perform the deduction safely.
- Historical purchases must not change when plan configuration changes.
- Authorization must be enforced by the backend, not only by the frontend.

The existing repository contains a React and Django scaffold. This describes the current starting point, not a finalized technology-stack decision. The stack and detailed architecture will be decided separately.

## 9. Product Success Criteria

The product should be considered functionally successful when:

1. Employees can register, maintain profiles, and upload CVs.
2. Employees can review and confirm CV-extracted information before it is saved.
3. Employers can submit registration requests and receive payment instructions.
4. Employers can upload payment proof while their registration remains pending.
5. Authorized Subadmins can verify payment and approve or reject requests.
6. Approved requests create or activate employer accounts.
7. Approved payment requests credit the correct number of tokens exactly once.
8. Superadmins can configure QR images, payment instructions, subscription plans, prices, token allocations, and unlock costs.
9. Subadmins can modify only the settings permitted by their assigned permission groups.
10. Employers can search and filter candidate profiles.
11. Employers can unlock complete candidate profiles using tokens.
12. Employers can access protected contact information and download CVs only after a valid unlock.
13. Token deductions and unlock records remain consistent.
14. Historical purchase and token records remain accurate after configuration changes.
15. Superadmins can manage platform data and permissions.
16. Important administrative and token-related actions are auditable.
17. The application works on desktop and mobile browsers.

## 10. Open Decisions

The following details must be finalized before or during detailed implementation planning:

### Employer registration and payment

- Final employee and employer registration fields.
- Whether employer registration requests can be edited after submission.
- Whether rejected requests can be resubmitted.
- Whether a rejected request retains its original payment proof and history.
- Whether employers select a plan before registration or during registration.
- Whether the QR code and payment instructions can change while requests are pending.
- Whether a pending request retains the QR/payment configuration shown when it was submitted.
- Whether the Subadmin must provide a verification reference or note when approving a payment.

### Subscription and tokens

- Exact subscription plans and their commercial details.
- Token cost for each candidate profile unlock.
- Whether tokens expire independently of the subscription.
- Whether unused tokens carry forward on renewal.
- Whether multiple active purchases can coexist.
- Whether package renewals can happen before expiry.
- Whether manual token adjustments require a second administrator's approval.
- Refund and cancellation behavior.

### Candidate access

- Whether a previously unlocked candidate can be accessed again without another deduction.
- Whether candidate unlock grants permanent access or time-limited access.
- Whether CV downloads are unlimited after unlock or subject to additional restrictions.
- Whether employees can hide their profiles from specific employers or categories of employers.

### CV and platform operations

- Exact CV extraction fields and supported document limitations.
- File-size limits and storage-retention rules.
- Whether account deletion or data-export functionality is required.

These decisions should be tracked in `docs/OPEN_QUESTIONS.md` and resolved before the relevant functionality is finalized.

## 11. Scope Governance

This document defines the current product understanding and scope.

If a requirement conflicts with this document, the conflict must be identified rather than silently resolved by implementation.

Changes to business workflows, financial rules, candidate-data access, user permissions, or product scope require explicit review and approval.

The technical implementation must follow the approved product behavior, not redefine it.