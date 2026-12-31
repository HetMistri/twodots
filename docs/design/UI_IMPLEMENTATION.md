# Twodots — UI Implementation Blueprint (React Port)

> ## ⛔ FRONTEND GATE — PHASE 9, NO CODE AUTHORIZED BY THIS FILE
>
> The React port is **Phase 9** (`docs/IMPLEMENTATION_PLAN.md` §14, tasks 9.1–9.14), gated on
> **explicit client design approval** (gate G9). `client/` today is the **stock Vite starter**
> (`react` + `react-dom` only; no router, data-fetching, forms, icons, or styling library installed).
> **This guide authorizes no code now.** Every dependency named below is **PROPOSED — approval required**
> before installation. Nothing here is presented as installed, and no accessibility conformance is claimed
> for the prototypes (§8).
>
> **Status:** v1.0 — 2026-12-30 (FE-IMPL-EXPAND-003, contract 1.0 frozen from ARCH-BLUEPRINT-002). Companion to
> the overhauled wireframes in `docs/design/pages/` (52 pages + hub). **Frozen rule (batch-003): there is no
> notifications UI surface** — no bell, no notifications page, no settings card, no backend scope. Toasts are
> transient in-page feedback only (§8); they are not a notifications feature. Do not build any notifications
> surface unless scope is explicitly approved through `docs/OPEN_QUESTIONS.md`.

---

## Sourcing and status conventions

This blueprint is organized into the ten sections of ARCH-BLUEPRINT-002 (§1–§10 below), applied 1:1 per the
task contract. All facts trace to approved documents: `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`
§14, `docs/OPEN_QUESTIONS.md`, and `docs/design/*.md` (`DESIGN_SYSTEM.md`, `SAAS_UI_POLICY.md`,
`WIREFRAME_GUIDE.md`, `REFERENCES.md`, `design-suggestion.md`). Where a fact comes from an approved source it is
tagged **APPROVED**. Where it needs explicit approval before any install or build it is tagged **PROPOSED**.
Where a decision is open and the affected behavior must stay blocked or interim it is tagged **UNRESOLVED**.

- **APPROVED** — accepted project direction; implementation must follow it.
- **PROPOSED** — needs explicit approval (dependency install, build, or architectural choice). Not installed.
- **UNRESOLVED** — open decision; affected routes/screens cannot be reported done until cleared.

**Silence is not approval.** Nothing in this file authorizes implementation. Backend endpoints named here are
cited from `ARCHITECTURE.md` §11.3 only; anything not in that catalogue is marked UNRESOLVED and must not be
implemented or mocked as real.

---

## 1. Stack decision table

### 1.1 Baseline (APPROVED)

| Decision | Choice | Source | Status |
|---|---|---|---|
| Build tool | Vite 8 | `ARCHITECTURE.md` §4 | APPROVED target |
| Framework | React 19.3 (SPA, no meta-framework such as Next.js) | `ARCHITECTURE.md` §4 | APPROVED target |
| TypeScript | TypeScript 7.1, `strict` + `noUncheckedIndexedAccess` recommended (verify installed TS at port time) | `ARCHITECTURE.md` §4 | APPROVED target |
| Hosting | Vercel SPA; `/api/*` rewritten to EC2 reverse proxy | D16, `ARCHITECTURE.md` §1.2, §3.5 | APPROVED target |
| API origin | Same-origin `/api/v1/*`; browser never calls EC2 infra hostname directly | `ARCHITECTURE.md` §3.5 | APPROVED |
| Auth transport | Django session cookie + `X-CSRFToken` header; **no JWT, no `Authorization` header, no token storage** | D2, `ARCHITECTURE.md` §11.1, §12.5 | APPROVED |
| Styling baseline | Plain CSS custom properties (primitive → semantic → component token layers) | `DESIGN_SYSTEM.md` §10, wireframe.css `:root` | APPROVED direction |
| Styling alternative | Tailwind CSS + shared component layer (shadcn-style primitives) mapped onto the same tokens | `ARCHITECTURE.md` §4 note | PROPOSED-optional |
| Tokens | Brand `#03045E/#023E8A/#0077B6/#0096C7/#00B4D8` (logo only), Page Ice `#F6FAFD`, semantics `#1F9D63/#B45309/#DC2626`, Poppins + Open Sans, solid colour (no gradients), radius 8/10/16/22, sidebar 262/72, topbar 64 | `DESIGN_SYSTEM.md` §2–§10 | APPROVED |

No framework meta-layer. The SPA sits behind the approved Vercel → EC2 routing arrangement.

### 1.2 Proposed dependencies (none installed today)

`client/package.json` contains only `react` + `react-dom` (Vite starter). Every row below is **PROPOSED — approval required** before installation. Check the then-current official docs for each library at install time; do not rely on remembered APIs.

| Need | PROPOSED candidate | Rationale | Approval flag |
|---|---|---|---|
| Routing | React Router (data router, lazy routes) | Role-based code-splitting (§9), URL-as-state, loaders | **PROPOSED — needs approval** |
| Server state / data fetching | TanStack Query | Cache, invalidation map (§6), polling with backoff, mutation retry rules | **PROPOSED — needs approval** |
| Forms | React Hook Form + Zod schemas | Server-fields → inline + summary binding (§7); client validation only, backend authoritative | **PROPOSED — needs approval** |
| Icons | lucide-react | Matches `DESIGN_SYSTEM.md` §5.3 iconography (1.75px stroke, 16/20/24px sizes) | **PROPOSED — needs approval** |
| Styling (default) | Plain CSS custom properties | Token fidelity; avoids framework restyle of pinned palette | Default plan |
| Styling (alternative) | Tailwind CSS + shadcn-style component layer | Same tokens mapped into theme; CSS variables remain authoritative | **PROPOSED-optional — approval required** |
| Unit + integration tests | Vitest + Testing Library | Component states, envelope mapping, `can()` matrix, money formatting | **PROPOSED — needs approval** |
| E2E tests | Playwright | Critical journeys, negative authorization/privacy cases | **PROPOSED — needs approval** |

No other dependency may be added without the §1 approval gate. Do not claim any of these are installed.

### 1.3 Environment configuration (APPROVED shapes; runtime values unverified at port time)

| Variable | Purpose | Exposure rule | Source |
|---|---|---|---|
| `VITE_API_BASE_URL` | API base, usually `/api` | Safe; same-origin only | `ARCHITECTURE.md` §13.4 |
| `VITE_RAZORPAY_KEY_ID` | Razorpay public key identifier for Checkout | Safe to expose (D27); never `key_secret` or webhook secret | `ARCHITECTURE.md` §13.2–13.4, D27 |
| `VITE_SENTRY_DSN` | Optional error reporting | Only if approved; no PII, IDs/references only | `ARCHITECTURE.md` §13.4 |

**Never place secrets in `VITE_*` variables.** Razorpay `key_secret` and webhook secret are server-only (D27, APPROVED). Public `key_id` delivery to checkout is **UNRESOLVED** (§10) — build the integration point, do not embed or invent a key.

### 1.4 Dependency install gate

Before any PROPOSED dependency is added: (1) confirm the functionality does not already exist; (2) inspect the existing dependency stack; (3) evaluate maintenance, compatibility, bundle-size, and security impact; (4) confirm architectural coupling is acceptable; (5) obtain explicit approval. Record the decision. Do not install infrastructure dependencies without a concrete requirement.

### 1.5 Version pinning & lockfile policy

Pin dependency versions; verify framework compatibility before installation; review dependency licenses; avoid duplicate libraries (`ARCHITECTURE.md` §4.1). Any new dependency must be reflected in `client/package.json` + lockfile only after approval; `client/` must remain buildable from a clean checkout.

---

## 2. client/src tree — file-by-file, naming conventions, import boundaries

### 2.1 Target tree (PROPOSED structure, not implemented; ~40 files)

```
client/src/
  main.tsx                  # Bootstrap only: providers + router mount (no feature logic)
  app/
    router.tsx              # Route table (§3), lazy boundaries per role area
    providers.tsx           # QueryClient (PROPOSED), AuthProvider, ToastProvider
    guards.tsx              # UX-only route guards (§4) — never authorization
  layouts/
    AppShell.tsx            # Sidebar + topbar + content slot (no bell, frozen rule)
    AuthLayout.tsx          # Split-screen public auth shell
    PublicLayout.tsx        # Landing / legal shell
    CheckoutLayout.tsx      # Focus mode: chrome hidden (§5)
  pages/
    public/
      Landing.tsx, Login.tsx, RegisterChooser.tsx,
      EmployeeRegister.tsx, EmployerRegister.tsx, OtpVerify.tsx,
      ForgotPassword.tsx, ResetPassword.tsx, Terms.tsx, Privacy.tsx,
      NotFound.tsx
    employee/
      Dashboard.tsx, Profile.tsx, UploadCv.tsx, ReviewConfirm.tsx,
      CvVersions.tsx, Preferences.tsx, Support.tsx, Settings.tsx
    employer/
      Dashboard.tsx, Search.tsx, CandidatePreview.tsx, CandidateFull.tsx,
      Cart.tsx, Checkout.tsx, Purchases.tsx, Orders.tsx, Downloads.tsx,
      Company.tsx, Support.tsx, Settings.tsx
    admin/
      Dashboard.tsx, Users.tsx, Subadmins.tsx, Categories.tsx,
      Prices.tsx, Orders.tsx, Tickets.tsx, Audit.tsx, Settings.tsx
    tickets/
      Mine.tsx              # Owner ticket list (shared by employee/employer)
    shared/
      NotFound.tsx, SessionExpired.tsx, Forbidden.tsx
  features/                 # One folder per domain; each owns api + types + hooks
    auth/         api.ts, types.ts, hooks.ts, components/
    otp/          api.ts, types.ts, hooks.ts, components/
    cv/           api.ts, types.ts, hooks.ts, components/
    employee/     api.ts, types.ts, hooks.ts, components/
    catalog/      api.ts, types.ts, hooks.ts, components/
    pricing/      api.ts, types.ts, hooks.ts, components/
    cart/         api.ts, types.ts, hooks.ts, components/
    checkout/     api.ts, types.ts, hooks.ts, components/
    payments/     api.ts, types.ts, hooks.ts, components/
    purchases/    api.ts, types.ts, hooks.ts, components/
    discovery/    api.ts, types.ts, hooks.ts, components/
    tickets/      api.ts, types.ts, hooks.ts, components/
    admin/        api.ts, types.ts, hooks.ts, components/
  components/
    ui/                     # Presentational primitives (never fetch): Button, Input, Label,
                            # HelpText, StatusPill, MoneyText, Icon, AvatarTile, Skeleton,
                            # Field, Modal, Drawer, Table shell, Toast
    domain/                 # Twodots-specific: CandidateCard, CartSummary, TicketThread,
                            # TicketComposer, PermissionMatrix, AttachmentList, MLReviewPanel
  lib/
    api/                    # client.ts (CSRF/session/envelope), errors.ts, pagination.ts,
                            # idempotency.ts
    auth/                   # AuthContext.ts, can.ts, session-expiry handling (§4)
    money.ts                # paise → ₹ display formatting ONLY (§7)
    format.ts               # dates/numbers, tabular numerals
  styles/
    tokens.css              # Primitive → semantic → component token layers (§5)
    base.css                # Reset, :focus-visible, prefers-reduced-motion (§8)
```

### 2.2 Component family reference (from design brief)

| Family | Members | Privacy-critical notes |
|---|---|---|
| Navigation | Sidebar, Topbar, Breadcrumbs | No bell element; superadmin badges on superadmin-only routes |
| Data display | DataTable, StatusBadge, Avatar | Wrapper-scroll tables; sticky headers |
| Candidate | CandidateCard (locked + unlocked), ProfileDetails, EntitlementBadge | **Locked ≠ CSS-blur of real data**; separate backend response representations |
| Search | SearchBar, FilterPanel, FilterChip | URL-synced filters; empty vs zero-results distinction |
| Upload | FileDropzone, UploadProgress, UploadStatus | Presigned upload; server limit only |
| Forms | FormField, Select, ValidationMessage | Inline + summary binding; Zod mirrors server |
| Payments | CartItem, PriceSummary, PaymentStatus | Server total_paise only; indeterminate verifying state |
| Administration | PermissionMatrix, BulkActionBar | Superadmin badges; disabled-with-reason for partial perms |
| Support | MessageBubble, InternalNote, TicketTimeline | Internal notes staff-only; never leak to owner threads |
| Feedback | Toast, Alert, EmptyState, ErrorState | Toasts transient only; no notifications surface |
| Overlays | Modal, Drawer, ConfirmationDialog | Focus trap + return; confirm creates new idempotency key |

### 2.3 File responsibilities (selected)

| File | Responsibility |
|---|---|
| `main.tsx` | Bootstrap only: providers + router mount. Imports nothing feature-specific. |
| `app/router.tsx` | Declares the route table (§3) with `React.lazy` boundaries per role area; no data fetching. |
| `app/providers.tsx` | Composes `QueryClientProvider` (PROPOSED), `AuthProvider`, `ToastProvider` at the shell root. |
| `app/guards.tsx` | UX-only redirects based on `can()`/`hasRole()`; never enforces authorization. |
| `layouts/AppShell.tsx` | Sidebar + topbar + content slot; nav items driven by `can(perm)`; superadmin badges on superadmin-only routes; no bell element. |
| `features/<domain>/api.ts` | Typed calls via `lib/api/client`; owns its DTOs and whitelist types; the only place in the feature that imports `lib/api`. |
| `features/<domain>/types.ts` | Request/response types for the domain; preview types are whitelist types with no protected fields. |
| `features/<domain>/hooks.ts` | Query/mutation hooks + invalidation keys (§6); no presentation logic. |
| `lib/api/client.ts` | `apiClient` core: `credentials: "include"`, `X-CSRFToken`, typed envelope, 401/403/429 handling, pagination, idempotency-key header. |
| `lib/auth/AuthContext.ts` | `me` bootstrap, loading gate, `can(perm)`, `hasRole(role)`, session-expiry handling (§4). |
| `lib/money.ts` | `formatPaise(paise): string` — display-only division by 100; **no chargeable-total computation**. |
| `styles/tokens.css` | Primitive → semantic → component token layers; values copied verbatim from `wireframe.css` `:root`. |
| `styles/base.css` | Reset, `:focus-visible` ring (2px solid brand-500 + 2px offset), `prefers-reduced-motion` kill-switch. |

### 2.4 Naming conventions

- Components: PascalCase (`CandidateCard.tsx`, `OtpInput.tsx`).
- Hooks: camelCase with `use` prefix (`useCandidates`, `useAuth`, `useCart`).
- Types/interfaces: PascalCase (`PreviewCandidate`, `CheckoutOrderResponse`, `FieldError`).
- Files: kebab-case, one component per file unless tightly coupled (`price-changed-modal.tsx`).
- Feature folders: one per domain (list in §2.1), each owning `api.ts`, `types.ts`, `hooks.ts`, and private `components/`.
- Constants: UPPER_SNAKE_CASE, scoped to the module that owns them.
- No Hungarian notation, no `_private` suffixes; privacy is enforced by type whitelists (§9), not naming.

### 2.5 Import boundaries (enforced by review + lint import rules where practical)

1. **Pages/containers own fetching.** A page (or its feature hook) calls the API, handles loading/empty/error/success, and passes plain props down.
2. **Presentational components receive props, never fetch.** `components/ui/*` and `components/domain/*` must not import `lib/api` or any feature `api.ts`. No raw server responses drilled into dumb components without mapping at the container boundary.
3. **Feature folders own their API + types.** Endpoints are called only from `features/<domain>/api.ts` (plus `lib/auth` for session bootstrap). No ad-hoc `fetch` in components.
4. **Types are whitelist types.** A preview DTO type literally has no protected fields (§9), so locked data cannot be rendered by accident.
5. **No global store by default.** Server state lives in the query cache (PROPOSED TanStack Query); UI state is local; auth state is the single `AuthContext` (§4). Introduce a store only for a demonstrated cross-feature need.

### 2.6 Allowed / forbidden imports (illustrative)

| From | May import | Must not import |
|---|---|---|
| `pages/*` | `features/*/hooks`, `components/*`, `lib/*` | `lib/api/client` directly (use feature hooks) |
| `components/ui/*` | other `components/ui/*`, `styles/tokens.css` | `lib/api`, `features/*`, `lib/auth` |
| `components/domain/*` | `components/ui/*`, `lib/money`, `lib/format` | `lib/api`, `features/*` |
| `features/<d>/api.ts` | `lib/api/client`, `lib/auth` | other features' `api.ts` |
| `features/<d>/hooks.ts` | own `api.ts`, `lib/api` query helpers | other features' hooks |

### 2.7 Module-boundary enforcement examples (PROPOSED lint rules)

Allowed — page calls its feature hook only:
```tsx
// pages/employer/search/CandidateSearch.tsx
import { useCandidates } from '@/features/discovery/hooks'
const { data, isLoading, error } = useCandidates(filters)
```

Forbidden — presentational component reaching into the API layer:
```tsx
// components/ui/CandidateCard.tsx  (FORBIDDEN)
import api from '@/lib/api/client'   // lint error: ui layer must not fetch
const { data } = await api.get(...)  // lint error
```

Allowed — domain component receives already-mapped props:
```tsx
// components/domain/CandidateCard.tsx
export function CandidateCard({ dto, variant }: { dto: PreviewCandidate; variant: ... }) { ... }
```

### 2.8 Feature-folder pattern

Every feature folder is self-contained: `api.ts` declares endpoint paths + typed calls; `types.ts` declares request/response DTOs; `hooks.ts` declares TanStack Query query/mutation hooks + invalidation keys; `components/` holds feature-private presentational components. Cross-feature communication happens only through pages/containers or shared `components/ui` + `components/domain`, never by one feature importing another feature's `api.ts`.

### 2.10 Browser and device support contract

- Supported viewports: 360, 390, 768, 1024, 1280 px (mobile, small tablet, tablet, desktop, large desktop).
- Pointer: touch-first hit areas ≥44px; mouse/keyboard fully supported; no touch-only gestures.
- Browsers: current stable Chrome, Firefox, Safari, Edge; no IE/legacy polyfills.
- Reduced motion: `prefers-reduced-motion` kill-switch in `styles/base.css`.
- High contrast: no colour-only information; tokens provide contrast anchors (verified at port time, §8.5).

### 2.9 File inventory summary (~40 planned files)

| Area | Files | Purpose |
|---|---|---|
| Bootstrap | `main.tsx` | Providers + router mount only |
| Router/providers/guards | `app/router.tsx`, `app/providers.tsx`, `app/guards.tsx` | Route table, provider composition, UX-only guards |
| Layouts | `layouts/AppShell.tsx`, `AuthLayout.tsx`, `PublicLayout.tsx`, `CheckoutLayout.tsx` | Shell, auth, public, focus-mode templates |
| Public pages (11) | `pages/public/{Landing,Login,RegisterChooser,EmployeeRegister,EmployerRegister,OtpVerify,ForgotPassword,ResetPassword,Terms,Privacy,NotFound}.tsx` | Public/auth/legal surfaces |
| Employee pages (8) | `pages/employee/{Dashboard,Profile,UploadCv,ReviewConfirm,CvVersions,Preferences,Support,Settings}.tsx` | Employee role area |
| Employer pages (11) | `pages/employer/{Dashboard,Search,CandidatePreview,CandidateFull,Cart,Checkout,Purchases,Orders,Downloads,Company,Support,Settings}.tsx` | Employer role area |
| Admin pages (10) | `pages/admin/{Dashboard,Users,Subadmins,Categories,Prices,Orders,Tickets,Audit,Settings}.tsx` + `pages/tickets/Mine.tsx` | Parameterized admin area + owner tickets |
| Shared pages (3) | `pages/shared/{NotFound,SessionExpired,Forbidden}.tsx` | Cross-role shared states |
| Feature modules (13 × 3) | `features/{auth,otp,cv,employee,catalog,pricing,cart,checkout,payments,purchases,discovery,tickets,admin}/{api,types,hooks}.ts` | API + types + hooks per domain |
| UI primitives (~13) | `components/ui/{Button,Input,Label,HelpText,StatusPill,MoneyText,Icon,AvatarTile,Skeleton,Field,Modal,Drawer,Table,Toast}.tsx` | Presentational atoms/molecules |
| Domain organisms (~7) | `components/domain/{CandidateCard,CartSummary,TicketThread,TicketComposer,PermissionMatrix,AttachmentList,MLReviewPanel}.tsx` | Twodots-specific organisms |
| Lib | `lib/api/{client,errors,pagination,idempotency}.ts`, `lib/auth/{AuthContext,can}.ts`, `lib/{money,format}.ts` | API client, auth, money/date formatting |
| Styles | `styles/{tokens,base}.css` | Token layers + reset/focus/reduced-motion |

---

## 3. Complete route table

Routes mirror wireframe filenames (`WIREFRAME_GUIDE.md` inventory). Guards decide *where to send* an unauthenticated or wrong-role browser for UX; the **server remains authoritative on every request** (§4).

### 3.1 Three application experiences

The frontend delivers three portal experiences that **share components but not navigation**:

1. **Employee portal** — `/employee/*` (profile, CV upload, review/confirm, versions, preferences, support, settings)
2. **Employer portal** — `/employer/*` (search, preview, cart, checkout, purchases, orders, downloads, company, support, settings)
3. **Administration portal** — `/admin/*` (users, subadmins, categories, skills, prices, orders, payments, purchases, downloads, refunds, employers, employees, tickets, audit, settings)

Each experience renders its own shell (`AppShell` variant driven by `permissions[]`), but reuses the same `components/ui` atoms and `components/domain` organisms.

### 3.2 Public routes

| Route | Purpose | Guard behaviour |
|---|---|---|
| `/` | Landing — pay-per-profile value, route to register/login | Public |
| `/login` | Sign in; 401 vague error; session-expired notice | Authenticated → role home |
| `/register` | Role chooser (employee / employer) | Public |
| `/register/employee` | Employee registration wizard (account step required, rest skippable) | Public |
| `/register/employer` | Employer registration (instant; no approval, no payment proof) | Public |
| `/otp-verify` | OTP entry: register, reset, deletion, subadmin-invite acceptance | Public |
| `/forgot-password` | Start password recovery (account-enumeration-safe) | Public |
| `/reset-password` | Set new password from emailed token | Public |
| `/terms` | Terms of Service (draft skeleton, OQ-029) | Public |
| `/privacy` | Privacy Policy (draft skeleton, OQ-029) | Public |
| `*` | 404 undiscoverable not-found | Catch-all, last |

### 3.3 Employee area (lazy-loaded chunk)

| Route | Purpose | Guard behaviour |
|---|---|---|
| `/employee` | Dashboard: next blocking step to a confirmable profile | Unauth → `/login?next=/employee` |
| `/employee/profile` | View/edit confirmed public profile content | Same |
| `/employee/upload-cv` | CV upload (PDF/DOCX), processing, extraction review entry | Same |
| `/employee/review-confirm` | ML suggestion review, correction, confirm | Same |
| `/employee/cv-versions` | CV version history, current first; generated-CV states | Same |
| `/employee/preferences` | Visibility / availability preferences | Same |
| `/employee/support` | Owner tickets (queue/detail only) | Same |
| `/employee/settings` | Account security, export, 31-day deletion grace | Same |

### 3.4 Employer area (lazy-loaded chunk)

| Route | Purpose | Guard behaviour |
|---|---|---|
| `/employer` | Dashboard: next step (search/cart/recent purchases) — **endpoint UNRESOLVED** (§10) | Unauth → `/login?next=/employer` |
| `/employer/search` | Candidate discovery, URL-persisted filters, grid/list | Same |
| `/employer/candidates/:id/preview` | Locked preview, `Candidate {id}`, undiscoverable-404 | Same; whitelist type only |
| `/employer/candidates/:id` | Full purchased profile (entitlement rechecked per request) | Same; server entitlement |
| `/employer/cart` | Cart review, backend-resolved prices, remove, 409 states | Same |
| `/employer/checkout` | Focus mode, Razorpay integration, verifying/payment states | Same; `key_id` delivery UNRESOLVED |
| `/employer/purchases` | Tabbed: Purchased profiles / Orders & payments / Downloads | Same |
| `/employer/orders` | Order/payment receipts and statuses | Same |
| `/employer/downloads` | CV download history (plain language) | Same |
| `/employer/company` | Company profile (endpoint scope UNRESOLVED) | Same |
| `/employer/support` | Owner tickets | Same |
| `/employer/settings` | Account security, export, deletion grace | Same |

`:id` in preview/full-profile routes is the opaque candidate identifier behind `Candidate {id}` (§9 whitelist).

### 3.5 Admin area — single parameterized set (lazy-loaded chunk)

One `/admin/*` area for subadmin + superadmin; no separate shells. Subadmins see granted sections and disabled-with-reason entries for other admin sections; superadmin-only sections are hidden from subadmins. Superadmins hold all assignable codenames implicitly (`ARCHITECTURE.md` §7.3). The Your access page shows the effective permission set from `GET /auth/me`.

| Route | Required permission (metadata) | Superadmin-only badge? | Notes |
|---|---|---|---|
| `/admin` | None (dashboard shell) | No | Scoped exception/needs-attention strip |
| `/admin/dashboard` | None | No | Subadmin: permission-scoped |
| `/admin/access` | None | No | Signed-in role and effective permissions |
| `/admin/users` | `view_users` | No | User table; ban/reactivate and export are permission-gated actions |
| `/admin/users/:id/ban` | `manage_users` | No | Subadmins may use when assigned `manage_users`; audited |
| `/admin/users/:id/reactivate` | `manage_users` | No | Subadmins may use when assigned `manage_users`; audited |
| `/admin/users/:id/export-csv` | `export_user_data` | No | Subadmins may use when assigned `export_user_data`; audited |
| `/admin/users/:id/deletion-request` | `request_user_deletion` | No | Pending-only |
| `/admin/subadmins` | `manage_subadmins` | **Yes** | Subadmin accounts + assignments |
| `/admin/subadmins/invite` | `manage_subadmins` | **Yes** | Invite flow |
| `/admin/subadmins/invite/verify` | `manage_subadmins` | **Yes** | Invite acceptance verification |
| `/admin/groups` | `manage_permission_groups` | **Yes** | Permission groups + matrix |
| `/admin/categories` | `manage_categories` | No | CRUD; subadmin only with granted catalogue perms |
| `/admin/skills` | `manage_categories` | No | CRUD; subadmin only with granted catalogue perms |
| `/admin/prices` | `manage_profile_prices` | No | Price versions; create only with permission |
| `/admin/orders` | `view_orders` | No | Platform-wide, read-only staff list; order item candidate IDs and category snapshots only |
| `/admin/payments` | `view_payments` | No | Platform-wide, read-only; provider signatures and webhook payloads excluded |
| `/admin/purchases` | `view_purchases` | No | Platform-wide, read-only entitlement and generated-CV download summary; no CV file access |
| `/admin/downloads` | `view_downloads` | No | Platform-wide, read-only exact-version download log; no CV file access |
| `/admin/refunds` | `manage_refunds` | No | Manual, audited |
| `/admin/employers` | `view_employers` | No | |
| `/admin/employees` | `view_employees` | No | |
| `/admin/tickets` | `view_tickets` | No | Staff queue |
| `/admin/tickets/:id` | `manage_tickets` / `view_ticket_internal_notes` | No | Inspector; internal notes staff-only |
| `/admin/audit` | `view_audit_logs` | No | Read-only; export UNRESOLVED (§10) |
| `/admin/settings` | `manage_platform_settings` | No | Gated sections explain who can grant |

**Superadmin-only badged** routes/actions are flagged in the navigation with a badge + lock glyph so scope is explicit; subadmin variants hide or show disabled-with-reason (§4 nav-builder).

### 3.6 Tickets (owner) — shared

| Route | Purpose | Guard behaviour |
|---|---|---|
| `/tickets` | Owner ticket list (all roles) | Authenticated; owner-scoped |
| `/tickets/mine` | Owner ticket list (alias) | Same |
| `/tickets/:id` | Owner thread + messages | Owner only |
| `/admin/tickets/*` | Staff queue/board/inspector (superadmin pattern) | `view_tickets` / `manage_tickets`; subadmin queue/detail only (no board/inspector) |

### 3.7 Shared routes

| Route | Purpose |
|---|---|
| `/session-expired` | Session-expiry landing with sanitized `next` return |
| `/forbidden` | Vague 403/E301 state (no metadata about what exists behind it) |
| `*` | 404 |

### 3.8 Lazy boundaries, guards, deep-link return

- **Lazy boundaries:** one chunk per role area (`employee`, `employer`, `admin`), one chunk for public auth, one chunk for checkout (+ Razorpay script loaded only on `/employer/checkout` — §8.6). Admin matrix, checkout, and ML review are split so employee/employer bundles carry no admin code.
- **Guards are UX only** (`ARCHITECTURE.md` §12.5): redirect on role mismatch; never authorization. Server enforces on every endpoint.
- **Deep-link return:** on 401, redirect to `/login?next=<intended-path>`. After login, return to `next` only if it is a same-origin internal path (sanitized: no host, no protocol, no `..`). Preserve entered form input in memory where the flow allows; promise only server-saved work (`SAAS_UI_POLICY.md` §8).
- **Deep-link sanitization pseudocode:**
  ```
  function sanitizeNext(next: string | null): string | null {
    if (!next) return null
    try { new URL(next, window.location.origin) } catch { return null }
    const u = new URL(next, window.location.origin)
    if (u.origin !== window.location.origin) return null
    if (next.includes('..')) return null
    return u.pathname + u.search + u.hash
  }
  ```
- **Concrete examples:** `/employer/candidates/42` → allowed (same-origin); `https://evil.com/` → rejected (origin mismatch); `/../admin` → rejected (traversal); `javascript:alert(1)` → rejected (not same-origin).

### 3.9 Guard pseudocode (role redirect, UX only)

```
function requireAuth(requiredRole?, requiredPerm?): ReactNode {
  if (auth.status === 'loading') return <LayoutSkeleton />
  if (auth.status === 'unauthenticated') return <Navigate to="/login?next=" + currentPath />
  if (requiredRole && !auth.hasRole(requiredRole)) return <Navigate to="/forbidden" />
  if (requiredPerm && !auth.can(requiredPerm)) return <Forbidden variant="403-vague" />
  return <Outlet />
}
```

---

## 4. Gating design (AuthContext, CSRF, nav-builder, denied variants)

### 4.1 AuthContext contract (APPROVED mechanics, PROPOSED implementation)

On app load: `GET /auth/me` → `{user, permissions[]}`.
- Until it resolves: render the **layout-shaped skeleton** (never a flash of another role's shell).
- `AuthProvider` holds `{user, permissions}` + helpers:
  - `can(permission: string): boolean` — drives rendering only (UX).
  - `hasRole(role: 'employee'|'employer'|'subadmin'|'superadmin'): boolean`.
- `can()` is **never** a security control; a hidden button is never authorization, and a shown button never implies the server will allow it (`ARCHITECTURE.md` §7.4, §12.5).
- Superadmin bypass: `role === 'superadmin'` → `can()` returns true for all assignable codenames (§7.3); nav renders superadmin badges on superadmin-only routes.

**AuthContext TS sketch:**
```ts
type User = { id: string; email: string; fullName: string;
  role: 'employee'|'employer'|'subadmin'|'superadmin'; permissions: string[] }
type AuthState = { user: User|null; status: 'loading'|'authenticated'|'unauthenticated'; error?: Error }
function useAuth(): AuthState & { can(perm: string): boolean; hasRole(role: User['role']): boolean }
```

**Usage example (UX gating only):**
```tsx
const { can, hasRole } = useAuth()
return (
  <SideNav>
    {hasRole('superadmin') && <NavItem href="/admin/users" badge="superadmin-only" />}
    {can('view_orders') && <NavItem href="/admin/orders" />}
    {!can('manage_profile_prices') && (
      <NavItem href="/admin/prices" disabled reason="Price management requires manage_profile_prices — request from superadmin" />
    )}
  </SideNav>
)
```

### 4.2 Role-based navigation (unified `/admin/*` shell)

The administration portal uses one `/admin/*` shell driven by `permissions[]` from `GET /auth/me`. For each nav item the visibility algorithm applies:

```ts
function buildNav(items[], auth): NavItem[] {
  return items.map(item => {
    if (!item.permission) return { ...item, visibility: 'SHOW' }
    if (auth.user.role === 'superadmin') {
      return { ...item, visibility: 'SHOW', badge: 'SUPERADMIN-BADGED' }
    }
    if (can(item.permission)) return { ...item, visibility: 'SHOW' }
    if (item.adminSurface && canPartially(item.permission)) {
      return { ...item, visibility: 'DISABLED-WITH-REASON', reason: whoCanGrant(item) }
    }
    return { ...item, visibility: 'HIDE' }
  })
}
```

**Concrete nav decisions:**
- Employee `can('view_own_tickets')` → SHOW `/tickets/mine`; `can('view_tickets')` false → HIDE `/admin/tickets`.
- Subadmin `can('manage_categories')` true → SHOW `/admin/categories`; `can('manage_profile_prices')` false → DISABLED-WITH-REASON `/admin/prices` ("Price management requires manage_profile_prices — request from superadmin").
- Superadmin → SHOW all `/admin/*` routes; only permission-group and Subadmin account management carry the SUPERADMIN-BADGED badge.

- Standard-user sections the actor cannot use are **HIDE** (cleaner).
- Admin surfaces the actor can partially see use **DISABLED-WITH-REASON** (lock glyph + who can grant + request path) — never a dead-end generic 403 (`SAAS_UI_POLICY.md` §4).
- Superadmin-only actions carry a visible badge so scope is explicit, not implied.
- `can()` drives visibility only; server authorization is re-checked on every request.

### 4.3 CSRF bootstrap + retry-once

- **Before the first mutation of a session:** `GET /auth/csrf` to establish the CSRF cookie; never invent a token client-side.
- Every mutation sends `credentials: "include"` and `X-CSRFToken` echoed from the cookie.
- **403 with CSRF failure →** re-bootstrap (`GET /auth/csrf`), then **retry the original mutation once**. A second failure surfaces the error state.
- **Permission 403s are not retried** — they receive the vague no-access state (§4.5).

**CSRF retry pseudocode:**
```
async function mutateWithCsrfRetry(request: () => Promise<Response>): Promise<Response> {
  let res = await request()
  if (res.status === 403 && isCsrfFailure(res)) {
    await bootstrapCsrf()   // GET /auth/csrf
    res = await request()   // retry once
  }
  return res
}
```

### 4.4 401 → login with sanitized next

- 401 (including expired session) → redirect to `/login?next=<intended-path>`.
- `next` must be a same-origin internal path; reject anything with a host, protocol, or traversal (§3.8).
- After login, return to `next`; otherwise role home.
- Session-expiry mid-flow (long CV review, cart): route to login with `next`, keep non-sensitive in-memory input where safe, re-bootstrap CSRF after re-login. Never auto-replay a payment or deletion mutation after re-login (retry-once applies to CSRF-403 only).

### 4.5 Denied variants

| Variant | Trigger | UX contract |
|---|---|---|
| 401 | Session expired / unauthenticated | `/login?next=<sanitized>`; layout-shaped skeleton while `me` resolves |
| 403 (permission) | `can()` false / server E301 | Vague state: "You don't have access to this section"; **no metadata** about what exists behind it; no enumeration |
| 404-collapsed | Unknown / hidden / unentitled candidate, order, ticket | Uniform "not found" state — no distinction between unknown, hidden, and unentitled (undiscoverable-404) |

**403/E301 state copy:** plain-language headline ("You don't have access to this section") + next step ("Contact your administrator" or "Request access"); never hints what exists behind the denial.

### 4.6 Session-expiry rules (UNRESOLVED details, interim documented)

- Session: 7-day sliding, 24-hour idle timeout (proposed interim per `OPEN_QUESTIONS.md` OQ-006/OQ-031; details deferred — gate G1).
- On expiry mid-task: redirect to login with safe `next`; promise only server-saved drafts (e.g. wizard step saves); **no unsaved-form-state guarantee**.
- Do not auto-replay payment or deletion mutations after re-login.

### 4.7 `can()` / `hasRole()` usage matrix

| Context | Helper | Allowed use | Forbidden use |
|---|---|---|---|
| Nav item visibility | `can(perm)` | SHOW / HIDE / DISABLED-WITH-REASON | Granting server access |
| Button render | `can(perm)` | Hide action button | Skipping server permission check |
| Route guard | `hasRole(role)` | UX redirect to role home | Authorizing an API call |
| Page content | `can(perm)` | Show/hide admin sections | Treating hidden UI as enforcement |
| Superadmin badge | `hasRole('superadmin')` | Badge superadmin-only routes | Assuming superadmin for non-superadmin |

---

## 5. Atomic component hierarchy

Build once in `components/ui` (primitives/atoms) + `components/domain` (organisms). Source = wireframe page(s) named. Every component renders its four states (loading/empty/error/success; zero-results distinct from empty per `SAAS_UI_POLICY.md` §4).

### 5.1 Atoms

| Atom | Props contract (sketch) | States | a11y requirements | Source wireframe |
|---|---|---|---|---|
| `Button` | `variant: primary\|secondary\|ghost\|danger`, `disabled?`, `loading?`, `onClick`, `children`, `size?: default\|compact` | default, hover, focus, disabled, loading | 44px default / 36px compact hit area; `aria-label` if icon-only; `:focus-visible` ring; `type="button"` default | `states-components.html`, `.btn.*` |
| `Input` | `name`, `type`, `value`, `onChange`, `error?`, `helper?`, `required?`, `label` | default, focus, error, disabled | Label above; `aria-invalid` + `aria-describedby` to error/helper; 44px height | `.field/.inp` |
| `Label` | `htmlFor`, `children`, `required?` | — | Explicit label-input association | All forms |
| `HelpText` | `id`, `children` | — | Referenced by `aria-describedby` | All forms |
| `StatusPill` | `tone: ok\|warn\|err\|info\|neu\|brand`, `label` | — | Text always present (never colour alone); dot decorative `aria-hidden` | States kit, tables |
| `MoneyText` | `paise: number\|null`, `inline?` | — | Tabular numerals; never computes a chargeable total; divides by 100 for display only | Cart, checkout, orders |
| `Icon` | `name` (lucide), `decorative?`, `ariaLabel?` | — | Icon-only buttons need `aria-label`; decorative icons `aria-hidden="true"`; no emoji-as-icon | All |
| `AvatarTile` | `initials`, `role?` | — | Initials tile only (no photo dependency); `aria-label` | Topbar, comments |
| `Skeleton` | `shape: text\|card\|table\|chip`, `busy?` | — | `aria-busy` region; decorative parts hidden | States appendix |
| `Toast` | `kind: success\|info\|error`, `message`, `dismiss?`, `count?` | — | Auto-dismiss 5s success/info; errors persist until dismissed; no PII | States appendix |
| `Link` | `to`, `external?` | — | Underline on hover/focus for non-button links; `rel` for external | All |
| `Breadcrumbs` | `items[]` | — | `aria-label="Breadcrumb"`, `nav` landmark | AppShell |
| `StatusBadge` | `tone`, `label` | — | Text label always present; colour supplementary | Tables, cards |
| `Avatar` | `initials`, `size?` | — | Initials tile; `aria-label`; no photo dependency | Topbar, comments |

### 5.2 Molecules

| Molecule | Props contract (sketch) | States | a11y requirements | Source wireframe |
|---|---|---|---|---|
| `FormField` | `label`, `error?`, `helper?`, `required?`, `children` | default, error | Label + describedby wiring; summary focus binds to field IDs | Forms |
| `Select` | `options[]` (from server lists), `value`, `onChange`, `error?` | default, open, error | Native `<select>` or accessible combobox; options from server, never hardcoded | Forms |
| `ValidationMessage` | `field`, `message` | — | `aria-live="polite"`; bound via `aria-describedby` | Forms |
| `OtpInput` | `value`, `onChange`, `onComplete`, `error?`, `purpose` | entry, wrong/expired, resend-throttle | `role="group"` + per-digit labels; `inputmode="numeric"`; `autocomplete="one-time-code"`; paste + arrow/backspace; enumeration-safe copy | `otp-verify.html` + 4 flows (§7) |
| `FilterChip` | `label`, `count?`, `removable`, `onRemove` | active, removed | Removable hit area ≥30px; keyboard removable | Search filters |
| `CartLineItem` | `candidate`, `unitPricePaise`, `version?`, `onRemove` | default, removed | Remove = labelled button per line; price is server value | Cart |

### 5.3 Organisms

| Organism | Props contract (sketch) | States | a11y requirements | Source wireframe |
|---|---|---|---|---|
| `CandidateCard` (+ locked / unlocked variants) | `variant: locked\|purchased\|incart`, `dto: PreviewCandidate` (whitelist type) | locked, purchased, in-cart | Locked variant renders no protected fields (absent by type); lock line inline text + lock icon; whole-card action has accessible name | Search, preview, cart, purchases |
| `ProfileDetails` | `dto: FullProfile` (entitlement-gated) | default, locked | Full fields only when entitlement present; server rechecks per request | Full profile |
| `EntitlementBadge` | `hasEntitlement: boolean` | unlocked, locked | Text + icon (never colour alone); "Access purchased" / "Locked" | Profile, cart |
| `SearchBar` | `value`, `onChange`, `filters[]` | default, empty, zero-results | Labelled landmark region; keyboard operable | Candidate search |
| `FilterPanel` | `filters`, `active[]`, `onClear`, `counts` | default, drawer-open | Fieldsets/labels; chips removable; "Show N results" on mobile | Candidate search |
| `FileDropzone` | `accept`, `serverLimit`, `onFiles`, `error?` | default, dragging, error | Native `<input type="file">` keyboard-operable; drag-drop enhancement only | Upload CV |
| `UploadProgress` | `phase: queued\|processing\|failed`, `message?` | queued, processing, failed | `aria-live="polite"` status text; no fake progress % | Upload CV |
| `UploadStatus` | `phase`, `retry?` | queued, processing, failed, manual-entry | Text status line; manual entry path on failed | Upload CV |
| `TicketThread` | `thread[]`, `canReply`, `attachmentsMeta` | default, empty, loading | Chronological list semantics; newest-first; inspector pinned on desktop | Support ×4 |
| `TicketTimeline` | `events[]` | default | Events timeline; metadata-only attachments | Ticket pages |
| `TicketComposer` | `canReply`, `internalNote?: boolean`, `onSubmit`, `attachmentsMeta` | default, sending, error | Internal-note variant visually + textually distinct ("staff-only note"); never leaks to owner threads | Ticket pages |
| `InternalNote` | `text`, `author?` | — | Label "Internal note (staff only)"; lock + background styling; excluded from owner responses | Ticket pages |
| `PermissionMatrix` | `groups[]`, `permissions[]`, `onSave` | default, saving, denied | Grid with row/col headers; roving tabindex for cells; risk tiers as text not colour alone | Superadmin groups |
| `BulkActionBar` | `actions[]`, `selection[]`, `onBulk` | default | Superadmin-only; disabled-with-reason if perm missing | Admin users |
| `AttachmentList` | `enabled: boolean`, `reason?`, `files[]` | enabled, disabled-with-reason | Disabled state explains why (never a bare greyed control); no download until endpoint exists (§10) | Ticket pages |
| `DataTable` | `columns`, `rows`, `onBulkAction?`, `caption` | loading, empty, zero-results, error | Real `<table>`, `<caption>`/aria-label, wrapper scroll (no page h-scroll), sticky header; bulk bar only where prop present (superadmin variant) | Admin/employer tables |
| `MLReviewPanel` | `fields[]`, `suggestion`, `onConfirm` | suggestion, editing, confirmed | Suggestion labelled as suggestion; editable fields; **no confidence %** until OQ-028 resolves | Review-confirm |
| `CheckoutFocusMode` | `children` | — | Hides sidebar/search/avatar chrome; focus stays in main flow | Checkout |
| `VerifyingPayment` | `phase: verifying\|webhook-pending\|failed\|confirmed` | — | `role="status`; "don't pay again" copy; grants nothing until purchases refetch | Checkout |
| `PriceChangedModal` | `oldTotalPaise`, `newTotalPaise`, `onConfirmNewKey`, `onCancel` | — | Modal focus trap + return (§8); confirm creates new idempotency key (§6) | Checkout 409 |
| `AppShell` / `SideNav` | `role`, `permissions`, `items[]`, `cartCount?` | — | Landmarks; `aria-current="page"`; drawer ≤900px with scrim + Esc; **no bell element** | All app pages |
| `TopBar` | `title`, `search?`, `avatar`, `roleChip` | — | Search is a labelled landmark region; icon buttons labelled; **no notifications button** | All app pages |
| `Modal` | `open`, `onClose`, `children`, `title` | — | Focus trap; Escape closes; trigger regains focus | All overlays |
| `Drawer` | `open`, `onClose`, `children`, `title` | — | Focus trap; Escape closes; backdrop click closes; trigger regains focus | Filter panel mobile |
| `ConfirmationDialog` | `open`, `onConfirm`, `onCancel`, `confirmLabel`, `message` | — | Destructive action confirmation; explicit confirm button; no auto-submit | Destructive taxonomy |

**CandidateCard locked variant contract:** `PreviewCandidate` whitelist type contains only `{id, category, subcategory, skills[], experience, city, availability, price/state}`. Protected fields (email, phone, CV ref, real name) are absent by type — the locked component receives no protected data whatsoever, so it cannot leak via DOM, CSS hiding, or accidental render.

**Locked vs unlocked — never CSS-blur real data into DOM:** The locked card and unlocked card consume **separate backend response representations**. Locked: anonymous identifier, headline, skills, experience summary, city, category, backend price, "Add to cart", locked line "Contact & CV available after purchase". Unlocked: full name, contact, CV download (entitlement-gated). No component may render a protected field with `opacity: 0`, `visibility: hidden`, or `clip` to hide it — the field simply is not in the payload the component receives.

**TicketComposer internal-note variant:** when `internalNote` is true, the field is labelled "Internal note (staff only)" and the submit handler posts to a staff-only endpoint; the rendered note is tagged `is_internal` server-side and is excluded from owner ticket responses (`ARCHITECTURE.md` §6.9).

**Table rendering:** DataTable uses a scroll wrapper (no page horizontal scroll) with sticky header. Board↔table alternative: ticket board always has a table-view keyboard path; no drag-only operations.

### 5.4 Templates

| Template | Purpose | Role-specific variation |
|---|---|---|
| `AppShell` | Sidebar + topbar + content slot | Nav from `can(perm)`; superadmin badges on superadmin-only routes; no bell |
| `AuthLayout` | Split-screen public auth shell | Login/register/OTP/reset |
| `PublicLayout` | Landing / legal shell | Landing, terms, privacy, 404 |
| `CheckoutLayout` | Focus mode (chrome hidden) | Employer checkout only |

### 5.5 Pages (route → component → mandatory states → source wireframe)

| Route | Page | States required | Source wireframe |
|---|---|---|---|
| `/` | Landing | default | `landing.html` |
| `/login` | Login | default, 401 vague, session-expired | `login.html` |
| `/register` | RegisterChooser | default | `register.html` |
| `/register/employee` | EmployeeRegister | step errors (summary + inline), skipped summary | `employee-register.html` |
| `/register/employer` | EmployerRegister | step errors, skipped summary | `employer-register.html` |
| `/otp-verify` | OtpVerify | entry, wrong/expired code | `otp-verify.html` |
| `/forgot-password` | ForgotPassword | reset-sent (vague) | `forgot-password.html` |
| `/reset-password` | ResetPassword | mismatch/short-password errors | `reset-password.html` |
| `/terms` | Terms | draft skeleton | `terms.html` |
| `/privacy` | Privacy | draft skeleton | `privacy.html` |
| `*` | NotFound | not found | `404.html` |
| `/employee` | EmployeeDashboard | next-step, empty progress | `employee-dashboard.html` |
| `/employee/profile` | EmployeeProfile | saved, validation errors | `employee-profile.html` |
| `/employee/upload-cv` | UploadCv | queued/processing/failed-manual | `employee-upload-cv.html` |
| `/employee/review-confirm` | ReviewConfirm | suggestion review, confirm | `employee-review-confirm.html` |
| `/employee/cv-versions` | CvVersions | version list, generated-CV states | `employee-cv-versions.html` |
| `/employee/preferences` | Preferences | saved preference, invariant copy | `employee-visibility-preferences.html` |
| `/employee/support` | EmployeeSupport | ticket list/thread, attachment-disabled | `employee-support.html` |
| `/employee/settings` | EmployeeSettings | danger-zone 31-day grace confirm | `employee-settings.html` |
| `/employer` | EmployerDashboard | next-step, empty cart state | `employer-dashboard.html` |
| `/employer/search` | CandidateSearch | grid/list, zero-results vs empty, locked line | `employer-candidate-search.html` |
| `/employer/candidates/:id/preview` | CandidatePreview | locked, undiscoverable-404 | `employer-candidate-preview.html` |
| `/employer/candidates/:id` | CandidateFull | locked/unlocked toggle via entitlement | `employer-candidate-full.html` |
| `/employer/cart` | Cart | price_changed / duplicate 409 | `employer-cart.html` |
| `/employer/checkout` | Checkout | verifying/webhook-pending/failed | `employer-checkout.html` |
| `/employer/purchases` | Purchases (tabbed) | purchased list | `employer-my-purchases.html` |
| `/employer/orders` | EmployerOrders | paid/failed/pending badges | `employer-orders-payments.html` |
| `/employer/downloads` | Downloads | history list | `employer-download-history.html` |
| `/employer/company` | CompanyProfile | saved, endpoint-unresolved note | `employer-company-profile.html` |
| `/employer/support` | EmployerSupport | ticket list/thread | `employer-support.html` |
| `/employer/settings` | EmployerSettings | danger-zone 31-day grace confirm | `employer-settings.html` |
| `/admin/*` | Admin pages (parameterized) | loading/empty/error/success, disabled-with-reason | `subadmin-*.html` / `superadmin-*.html` |
| `/tickets`, `/tickets/mine` | TicketsMine | owner list, empty, error | `*support*.html` |

**Per-page state rule:** every page renders loading (layout-shaped skeleton) before data arrives, empty (why + one primary CTA) when there is genuinely nothing, zero-results ("No candidates match — Clear filters") when filters exclude everything, and error (inline + summary bound to server fields, input preserved) on failure.

**Empty vs zero-results distinction on discovery:** Empty = no data at all (e.g. no candidates in system); zero-results = filters applied but nothing matches ("No candidates match — Clear filters"). These are visually and textually distinct states.

**Stages not claimed successful until backend confirms:** No fake progress percentages. Upload, extraction, payment, and confirmation stages render only backend-confirmed states (queued/processing/failed/manual/verified/unavailable).

### 5.6 Consolidation plan — 5 parameterized duplicate pairs (APPROVED as build-time guidance)

One component/route each, permission-variant props from `can(perm)`; prototype divergences preserved:

| Pair (subadmin ⇄ superadmin) | One built surface | Preserved divergence |
|---|---|---|
| users | `/admin/users` | Bulk-action bar superadmin-only; subadmin variant omits it, actions disabled-with-reason |
| categories-skills | `/admin/categories` | Subadmin rendered only with granted catalogue permissions, else disabled-with-reason |
| profile-prices | `/admin/prices` | Create-version only with `manage_profile_prices`; subadmin variant view/locked otherwise |
| orders-payments | `/admin/orders` | Superadmin inspects across employers; subadmin read-only unless view permissions granted |
| audit-log | `/admin/audit` | Export control superadmin-only **and endpoint UNVERIFIED**; subadmin sees permitted rows, no export |

Support ×4 consolidate to one tickets component (owner view vs staff queue/board/inspector); **subadmin tickets have no board/inspector** — preserve via props, do not upgrade. Settings ×4 → one shell with role sections. Employer histories ×3 → one tabbed Purchased-profiles area (`WIREFRAME_GUIDE.md` consolidation targets).

### 5.8 TypeScript prop contracts (reference sketches)

These are implementation sketches for Phase 9; they are PROPOSED and not installed. They illustrate the whitelist-typing and prop-boundary discipline.

**CandidateCard locked vs unlocked:**
```tsx
type PreviewCandidate = {
  id: string
  category: string
  subcategory: string
  skills: string[]
  experience: string
  city: string
  availability: string
  priceState: 'available' | 'sold' | 'hidden'
}
// Protected fields (email, phone, cvRef, fullName) are ABSENT by type.

export function CandidateCard({ dto, variant }: {
  dto: PreviewCandidate
  variant: 'locked' | 'purchased' | 'inCart'
}) { ... }
```

**PriceChangedModal:**
```tsx
export function PriceChangedModal({ open, onClose, oldTotalPaise, newTotalPaise,
  onConfirmNewKey, onCancel }: {
  open: boolean
  onClose: () => void
  oldTotalPaise: number
  newTotalPaise: number
  onConfirmNewKey: () => void
  onCancel: () => void
}) { ... }
```

**VerifyingPayment:**
```tsx
export function VerifyingPayment({ phase }: {
  phase: 'verifying' | 'webhook-pending' | 'failed' | 'confirmed'
}) { ... }
```

**OtpInput:**
```tsx
export function OtpInput({ value, onChange, onComplete, error, purpose }: {
  value: string
  onChange: (code: string) => void
  onComplete: (code: string) => void
  error?: string
  purpose: 'register' | 'reset' | 'deletion' | 'invite'
}) { ... }
```

**DataTable:**
```tsx
export function DataTable<T>({ columns, rows, onBulkAction, caption }: {
  columns: { key: string; label: string }[]
  rows: T[]
  onBulkAction?: (ids: string[]) => void
  caption: string
}) { ... }
```

### 5.9 Component rollout summary by phase

| Phase | Component families introduced | Notes |
|---|---|---|
| 9.2 | Button, Input, Label, HelpText, StatusPill, MoneyText, Icon, AvatarTile, Skeleton, Toast, Field | Atoms + state views |
| 9.3–9.4 | OtpInput, FileDropzone, UploadProgress, UploadStatus, CandidateCard (locked) | Auth + employee flows |
| 9.5–9.6 | DataTable, FilterPanel, FilterChip, SearchBar, CartLineItem, PriceSummary | Discovery + cart |
| 9.7 | CheckoutFocusMode, VerifyingPayment, PriceChangedModal, PaymentStatus | Checkout |
| 9.8–9.9 | ProfileDetails, EntitlementBadge, TicketThread, TicketComposer, InternalNote, TicketTimeline, PermissionMatrix, BulkActionBar | Protected + admin |
| 9.10–9.14 | Modal, Drawer, ConfirmationDialog, Alert, EmptyState, ErrorState, Breadcrumbs | Overlays + feedback |

### 5.7 State-rendering contract per component type

| Component type | Loading state | Empty state | Zero-results state | Error state | Success state |
|---|---|---|---|---|---|
| List/table (DataTable) | Layout-shaped skeleton rows | "No [items] yet" + primary CTA | "No [items] match — Clear filters" | Inline + summary, input preserved | Toast with real count + refetch |
| Card grid (CandidateCard) | Skeleton cards | "No candidates" + reset filters | "No candidates match — Clear filters" | Error banner + retry | "Added to cart" toast |
| Form (FormField/OtpInput) | Submit disabled + spinner | n/a | n/a | Inline per field + summary focus | Success toast + redirect |
| Modal (PriceChangedModal) | Skeleton body | n/a | n/a | Error copy + retry | Confirm → new idempotency key |
| Status indicator (StatusPill) | Skeleton pulse | n/a | n/a | `err` tone + text label | `ok` tone + text label |

---

## 6. Data layer

### 6.1 apiClient core contract (lib/api/client.ts)

```ts
// Contract sketch — types shown; implementation at Phase 9
type FieldError = { field: string; code: string; message: string }
type EnvelopeError = { code: string; message: string; fields: FieldError[] }
type ApiResponse<T> = { data?: T; error?: EnvelopeError }
```

**`apiClient` request function sketch:**
```ts
async function apiClient<T>(input: RequestInfo, init: RequestInit = {}): Promise<ApiResponse<T>> {
  const res = await fetch(input, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init.headers },
    ...init,
  })
  if (res.status === 401) throw new AuthError(res)   // → /login?next=
  if (res.status === 403 && isCsrfFailure(res)) { await bootstrapCsrf(); return apiClient(input, init) }  // retry once
  if (res.status === 403) throw new PermissionError(res)   // vague E301 state, no retry
  if (res.status === 429) throw new ThrottleError(res)     // honor Retry-After
  const body = await res.json()
  return body
}
```

- **Transport:** every request `credentials: "include"`. Same-origin `/api/v1/*` via Vercel rewrite.
- **No bearer tokens, no JWT, no token storage** — the generic "store a JWT" tutorial pattern does not apply. `Authorization` header is never used.
- **CSRF:** mutations send `X-CSRFToken` echoed from the CSRF cookie. Bootstrap with `GET /auth/csrf` before the first mutation of a session (§4.3).
- **Typed error envelope** `{code, message, fields}` (DRF-normalised live shape). Map `fields[]` to inline errors + focused summary (§7). The E001–E501 taxonomy in `SAAS_UI_POLICY.md` §8 is the target UX contract; the live-envelope → E-code mapping is **UNRESOLVED** (§10). Render `message` + field copy; **never render codes to users**; do not hardcode a mapping.
- **401 →** redirect `/login?next=<sanitized>` (§4.4).
- **403 CSRF →** bootstrap + retry once; permission 403 → vague E301 state, no retry.
- **429 →** dedicated throttle state: plain copy + wait/retry affordance; honor `Retry-After` if present. Applies to auth/OTP/checkout/ticket mutations.
- **Pagination:** `{count, next, previous, results}`; default page size **20**, max **50** (`ARCHITECTURE.md` §11.1). Tables never request more than max; admin lists paginate, never fetch-all.
- **Idempotency (checkout):** key generated client-side (`crypto.randomUUID()`, truncated/encoded to **≤40 chars**), sent as `Idempotency-Key`, scoped by authenticated employer server-side. New key per new cart contents and per explicit changed-price re-confirmation; reuse only for safe retry of the *same* intended order. Checkout endpoint is the authenticated employer's orders-checkout route (contract frozen batch-002; verify exact path in `ARCHITECTURE.md` at port time). `price_changed` 409 → `PriceChangedModal` with server totals; confirm only with a new key.
- **Polling — only** for (a) CV extraction status and (b) generated-CV status: exponential backoff (2s→4s→8s… capped), stop on terminal state/failure/unmount. Never poll orders/purchases opportunistically. Payment confirmation uses bounded order-status refetch (§6.6), not open polling.

### 6.2 Cart & checkout (privacy + financial criticality)

**Itemised cart snapshot:** Cart renders `unit_price_paise` + `version` per item (server values) and `total_paise` from the server. `PriceSummary` atom divides by 100 for display only. The client **never computes a chargeable total**: cart/checkout totals, price-change deltas, receipt amounts are server values (`{server_total}`). No floating-point money math anywhere.

**Checkout as a separate step:** Cart review (`/employer/cart`) and checkout (`/employer/checkout`) are distinct pages. Checkout renders `CheckoutFocusMode` (chrome hidden, focus stays in main flow).

**Price-change confirmation:** On 409 `price_changed`, `PriceChangedModal` shows server old → new total, requires explicit confirm, and generates a **new** `Idempotency-Key`. Confirm without a new key is forbidden.

**Verifying payment:** After Razorpay returns, `VerifyingPayment` renders an **indeterminate** verifying state. It grants nothing until the purchases refetch proves entitlement server-side. "Don't pay again" copy; no fake progress %.

### 6.3 Per-resource endpoint modules table (13 domains)

All paths cited from `ARCHITECTURE.md` §11.3. Anything outside this catalogue is marked UNRESOLVED (§10).

| # | Domain module | Endpoints (method + path) | Access | Status |
|---|---|---|---|---|
| 1 | auth | POST `/auth/register/employee`, `/auth/register/employer`; POST `/auth/login`, `/auth/logout`; GET/PATCH `/auth/me`, `/auth/me/profile`; GET `/auth/me/export-csv` | Public / authenticated | APPROVED (catalogue) |
| 2 | otp | POST `/auth/otp/verify`; POST `/auth/password-reset/request`, `/auth/password-reset/confirm` | Public, purpose-scoped | APPROVED (catalogue) |
| 3 | cv | POST `/employee/cv/upload-intent`, `/employee/cv/upload-intent/{id}/complete`; GET `/employee/cv/{id}/extraction`; POST `/employee/cv/{id}/confirm`; GET `/employee/cv` | Employee own | APPROVED (catalogue) |
| 4 | employee | GET/PATCH `/employee/profile`, `/employee/experience`, `/employee/education`; PATCH `/employee/preferences`; GET `/employee/dashboard` | Employee own | APPROVED (catalogue) |
| 5 | catalog | GET `/catalog/categories`, `/catalog/skills` | Authenticated | APPROVED (catalogue) |
| 6 | pricing | GET `/pricing/profile/{employee_id}` | Employer | APPROVED (catalogue) |
| 7 | cart | GET `/cart`; POST `/cart/items`; DELETE `/cart/items/{id}` | Employer own | APPROVED (catalogue) |
| 8 | checkout | POST `/checkout/orders` (idempotency required) | Employer | APPROVED (catalogue) |
| 9 | payments | POST `/payments/razorpay/verify`; POST `/payments/razorpay/webhook`; GET `/employer/payments` | Authenticated employer / public webhook | APPROVED (catalogue) |
| 10 | purchases | GET `/employer/purchases`; GET `/employer/downloads` | Employer own | APPROVED (catalogue) |
| 11 | discovery | GET `/candidates`; GET `/candidates/{id}/preview`; GET `/candidates/{id}`; POST `/candidates/{id}/cv/download` | Employer / entitlement | APPROVED (catalogue) |
| 12 | tickets | POST `/tickets`; GET `/tickets/mine`, `/tickets/mine/{id}`; POST `/tickets/mine/{id}/messages` | Owner | APPROVED (catalogue) |
| 13 | admin | CRUD `/admin/categories`, `/admin/skills`, `/admin/profile-prices`; GET `/admin/orders`, `/admin/payments`, `/admin/purchases`, `/admin/downloads`, `/admin/employers`, `/admin/employees`, `/admin/audit-logs`; POST `/admin/refunds`; CRUD `/admin/groups`, `/admin/subadmins`; CRUD `/admin/users`, `/admin/users/{id}`, ban/reactivate/export-csv/deletion-request | Permission per row (`ARCHITECTURE.md` §11.3) | APPROVED (catalogue) |

UNRESOLVED endpoints (not in §11.3 catalogue): employer dashboard aggregate, employer company-profile scope, audit-log export, ticket-attachment download (§10).

### 6.4 Query-key taxonomy (PROPOSED TanStack Query keys)

| Concern | Query key | Notes |
|---|---|---|
| Session | `['me']` | Invalidated on permission changes, settings save, deletion schedule/cancel |
| Candidate list | `['candidates', 'list', filters]` | filters synced to URL (§6.7) |
| Preview | `['candidates', 'preview', id]` | Whitelist type only |
| Full profile | `['candidates', 'full', id]` | Entitlement rechecked per request |
| Cart | `['cart']` | Invalidated on add/remove |
| Orders | `['orders']`, `['orders', id]` | Refetched after verified payment before unlock |
| Payments | `['payments']` | |
| Purchases | `['purchases']` | Refetched after checkout success |
| Downloads | `['downloads']` | |
| Tickets (mine) | `['tickets', 'mine']`, `['tickets', 'mine', id]` | |
| Admin tables | `['admin', resource, filters]` | Paginated, never fetch-all |
| Prices | `['prices']` | Invalidated on create/retire |

No protected payloads persisted to durable client storage; cache keys contain IDs/references only (§8.9 observability).

### 6.5 Mutation → invalidation map (minimum)

| Mutation | Invalidate / refetch before showing success |
|---|---|
| CV confirm | employee dashboard, profile, CV versions |
| Checkout verify success | **purchases + orders refetch first** — unlock UI only from refetched server truth (§6.2) |
| Cart add/remove | cart query, header cart count |
| Ticket create/reply/status | ticket list + thread queries |
| Price create/retire | prices table, affected counts |
| Settings save / deletion schedule / cancel | settings + `auth/me` as applicable |
| Permission-group change | `auth/me`, admin users/groups |

No optimistic updates for money, entitlement, or profile-confirm (§6.2).

### 6.6 Presigned upload sequence (CV)

1. `POST /employee/cv/upload-intent` `{filename, contentType, size}` → [server] presigned PUT URL + file-ref + `{server limit}` placeholder (§7.1 binding).
2. Browser PUT file directly to presigned URL (never through app server; no CV bytes in app logs).
3. `POST /employee/cv/upload-intent/{id}/complete` `{file-ref}` → extraction queued.
4. Poll extraction status (backoff, §6.1) → processing → failed → failed-manual state (manual entry path).
5. Ready: `MLReviewPanel` shows extracted fields + suggested category (labelled suggestion).
6. Employee edits/corrects → `POST /employee/cv/{id}/confirm` → [server] confirmed profile (invalidation §6.5).
7. Profile confirmation queues generated-CV creation → poll generation → ready (version + date) \| failed (uploaded source remains private; retry generation is available). Employers receive only the current ready generated profile CV.

### 6.7 Checkout idempotency lifecycle

1. Employer opens checkout → generate `Idempotency-Key` (`crypto.randomUUID()` ≤40 chars).
2. `POST /checkout/orders` with key → [server] order created or existing order returned for duplicate key.
3. 409 `price_changed` → `PriceChangedModal` (server old/new totals) → employer confirms with **new key**.
4. Razorpay Checkout opens (public key + order ID + amount from backend only; key delivery UNRESOLVED §10).
5. Razorpay returns → `VerifyingPayment` (verifying → webhook-pending tolerated).
6. Bounded order-status refetch → on server success only: refetch **purchases first**, entitlement present server-side → unlock UI.
7. Failure/conflict → failed state, cart unchanged, nothing granted.
Client-reported payment success is never sufficient — success renders only after the purchases refetch proves entitlement.

### 6.8 Optimistic-update ALLOW/BAN list

| ALLOW (reversible, non-financial) | BAN (money / entitlement / confirm) |
|---|---|
| Preference toggles (e.g. view mode, if persisted) | CV confirm |
| UI-only filter/sort toggle state | Checkout / payment |
| Search view mode (grid/list) | Price create/retire |
| | Ticket status changes with money implications |
| | Any profile-confirm mutation |
| | Entitlement-affecting action |

### 6.9 URL-state sync

Filters, tabs, view mode, sort, page, and open record live in the URL (`SAAS_UI_POLICY.md` §4). Search filters use the frozen exact-match set `keyword, category, subcategory, city, experience_months` (exact months only, no ranges). Refresh, Back, and deep links must all work.

### 6.10 Cache freshness

- `staleTime` tuned per resource (cart/purchases short; catalogue longer).
- `refetchOnReconnect` for entitlement- and payment-sensitive queries.
- No persistence of protected data to `localStorage`/`sessionStorage` (`ARCHITECTURE.md` §12.5).
- Query keys never contain PII; IDs/references only (§8.9 observability).

### 6.11 apiClient error-state decision tree

```
Response status
├── 2xx → return { data }
├── 400/409 → envelope {code,message,fields} → map fields[] to inline errors +
              summary role="alert", focus summary, preserve input
├── 401 → throw AuthError → router redirects /login?next=<sanitized>
├── 403 (CSRF) → bootstrapCsrf() → retry once → if still 403, error state
├── 403 (permission) → throw PermissionError → vague E301 state, no retry, no metadata
├── 404 → undiscoverable-404 state (uniform for unknown/hidden/unentitled)
├── 429 → throttle state with Retry-After + wait/retry affordance
└── 5xx → generic error state, input preserved, no retry of payment/deletion
```

---

## 7. Forms system

### 7.1 Zod schemas mirroring server (PROPOSED; server authoritative)

- Zod schemas are **UX-only client validation** and must mirror — never contradict — server messages (`ARCHITECTURE.md` §4 forms note; `SAAS_UI_POLICY.md` §8).
- On 400/409 envelope: map `fields[]` to inline errors under fields (`aria-invalid` + `aria-describedby`), render a summary at top (`role="alert"`) whose links focus the fields, move focus to the summary on failed submit, and **preserve all entered input**.
- Enum/list fields (categories, skills, cities, experience months) come from server lists; never hardcode catalogue values in the client.

**Zod schema sketch (registration):**
```ts
import { z } from 'zod'
export const RegisterSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm: z.string(),
  fullName: z.string().min(1, 'Enter your full name'),
  terms: z.boolean().refine(v => v === true, 'You must accept the terms'),
}).refine(d => d.password === d.confirm, {
  path: ['confirm'], message: 'Passwords do not match',
})
```

**Zod schema sketch (admin price input — paise):**
```ts
export const PriceSchema = z.object({
  amountPaise: z.number().int().positive('Enter a valid amount in paise'),
  effectiveFrom: z.string().datetime(),
})
// Display layer converts paise → ₹ via MoneyText; payload stays integer paise
```

### 7.2 Server fields → inline + summary focus

Every form renders: label above input, helper text below, inline error wired with `aria-describedby`, summary at top focused on failed submit. Error copy is specific where safe (`E001`–`E401`-style field messages) and vague where detail would leak state (`E201` sign-in, `E202` account-may-exist, `E301` permission denied, `E501` payment failure — `SAAS_UI_POLICY.md` §8). Codes are internal/support-facing only, never rendered in the built UI.

### 7.3 Shared OtpInput — 4 flows

| Flow | Purpose | Copy constraints |
|---|---|---|
| Register verification | Employee/employer account activation | Enumeration-safe/generic ("If an account exists…", "Check your email…") |
| Password reset | New password from emailed link | Same generic copy regardless of cause |
| Account-deletion confirmation | 31-day grace scheduling | Same generic copy; wrong/expired codes show generic message |
| Subadmin-invite acceptance | Invite credentials setup | Same generic copy; invalid/expired invite |

Shared component: 6 digit boxes, `autocomplete="one-time-code"`, paste support, keyboard-operable, expiry/resend with throttle state. Never reveal which part of a code failed.

### 7.4 Paise integer inputs

Money is integer paise (INR) end-to-end (`D7`, `OQ-012`). Inputs collect ₹ from the user where editing an amount (e.g. admin price) and convert to paise for the payload; display formatting divides by 100 only (`MoneyText` atom). The client **never computes a chargeable total**: cart/checkout totals, price-change deltas, receipt amounts are server values (`{server_total}`). No floating-point money math anywhere.

**money.ts sketch:**
```ts
export function formatPaise(paise: number|null): string {
  if (paise == null) return '—'
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(paise / 100)
}
// NO: chargeableTotal() — totals come only from the server
```

### 7.5 File inputs

- Native `<input type="file">`, keyboard-operable, reachable + labelled; drag-drop is an enhancement, never the only path.
- Show accepted types (PDF/DOCX) and `{server limit}` from the server (10 MB CV, 10 MB ticket attachment — `OQ-014` final), never hardcoded constants.
- Text status line: queued / processing / failed.

### 7.6 Destructive confirm taxonomy

| Action | Confirm content | Backend gate |
|---|---|---|
| Account deletion | Consequences stated; 31-day grace; OTP (`account_deletion` purpose) | `POST /auth/me/deletion-request` + OTP verify |
| Cancel deletion | Restore active state | `POST /auth/me/deletion-request/cancel` |
| Ban user | Consequences + audit note | `manage_users`; permissioned Subadmin or Superadmin |
| Retire price | Consequence copy (historical orders untouched) | `manage_profile_prices`; audit-logged |
| Refund decision | Manual, audited, ticket-linked; no automatic money movement | `manage_refunds`; OBR-024 open |
| Revoke entitlement | Not automatic; follows approved refund policy | Server-only; no client trigger |

### 7.7 Form validation decision matrix

| Situation | Client (Zod) | Server (authoritative) |
|---|---|---|
| Required field empty | Inline error + summary focus | `E001`-style field error |
| Email format | `z.string().email()` | Re-validated server-side |
| Password mismatch | Cross-field refine | Re-checked server-side |
| Category/skill selection | Options from server list | Must be active configured value |
| Price amount (paise) | Integer, positive | Resolved from active ProfilePrice |
| File type/size | Accept hint + status line | Magic-byte + size validation server-side |
| Idempotency key | Generated ≤40 chars | Scoped uniqueness enforced server-side |

---

## 8. Cross-cutting standards

### 8.1 Error boundaries

- Route-level error boundary per role area + component boundary for domain organisms; fallback UI shows error state (input preserved where applicable), never a blank page or raw stack trace.
- Error reports/logs carry IDs/references only — no PII, CV text, OTPs, or form payloads (§8.7 security).

### 8.2 Toast rules

- Success/info: auto-dismiss 5s, icon + plain message, real counts ("2 profiles unlocked").
- Errors: persist until dismissed, actionable next step where useful, no PII, no provider internals.
- Never use toasts as a notifications surface (frozen rule batch-003; `OQ-030` deferred).

### 8.3 Loading / skeleton policy

- Layout-shaped `Skeleton` states shaped like destination content; spinners only for short actions.
- Four mandatory states on every view: loading · empty vs zero-results · error · success, plus domain states (locked, session-expired, 401/403, undiscoverable-404, 409, payment verifying/pending/failed, extraction, generated-CV, attachment-disabled).

### 8.4 URL-as-state

View toggles, tabs, filters, sort, pagination, and open record live in the URL; refresh/Back/deep links all work (`SAAS_UI_POLICY.md` §4; `WIREFRAME_GUIDE.md` responsive contract).

### 8.5 WCAG 2.1 AA implementation standards (port-time gate — **NOT verified** in prototypes)

Every box below is **unverified**; prototypes have not been audited. Adopt as Phase 9 exit gates (`IMPLEMENTATION_PLAN.md` §14 tasks 9.13/9.14). WCAG 2.2-only criteria flagged **PROPOSED**.

- [ ] Focus trap + focus return for every modal/drawer; Escape closes; backdrop click closes; trigger regains focus.
- [ ] Roving tabindex: tabs, segmented controls, permission matrix grid, board alternatives.
- [ ] `aria-pressed` (toggles), `aria-expanded` (disclosures/drawer), `aria-selected` (tabs/segments).
- [ ] Status always text + icon + colour — never colour alone (`StatusPill`, pipeline states).
- [ ] Touch/target size ≥44px (compact 36px buttons dense-admin only where wireframe specifies; chip-remove ≥30px).
- [ ] Visible `:focus-visible` ring (2px solid brand-500 + 2px offset) on every interactive element.
- [ ] `prefers-reduced-motion` kill-switch: animations/transitions/smooth-scroll disabled.
- [ ] Keyboard alternatives for board/drag (ticket board always has table-view path; no drag-only operations).
- [ ] Icon-only buttons carry `aria-label`; decorative icons `aria-hidden="true"`; no emoji-as-icon.
- [ ] Forms: labels above, helper text, inline errors wired with `aria-describedby`, summary focused.
- [ ] Landmarks + heading order; `lang="en"`; tables scroll inside wrappers (no page h-scroll).
- [ ] **PROPOSED (WCAG 2.2, needs approval):** target-size beyond 2.1 AA, redundant-entry and accessible-authentication enhancements in OTP/login.

Verification methods (not yet run): full keyboard walkthrough per screen, automated axe run in CI + manual screen-reader pass (NVDA/VoiceOver) on critical flows, responsive checks at 360/390/768/1024/1280, contrast computed from tokens. Record results per screen (§9 DoD); never claim AA from token arithmetic alone. **No accessibility conformance is claimed for any shipped UI.**

### 8.6 Performance (PROPOSED targets; not measured)

- Role-based route code-splitting: lazy-load per role area (admin matrix, checkout/Razorpay, ML review). Razorpay script loads only on `/employer/checkout`.
- Pagination everywhere (20 default / 50 max); virtualize only measured-long admin tables; candidate search paginates — never fetch-all-then-filter client-side.
- Skeletons, not spinners.
- Avatars are initials tiles (no photo dependency); presigned/private assets fetched per entitlement (no public predictable URLs).
- No optimistic updates for money, entitlement, or profile-confirm (§6.2).
- Measure before optimizing further (`ARCHITECTURE.md` §16).

### 8.7 Security & privacy implementation checklist

- [ ] **Whitelist-typed preview payload:** `PreviewCandidate` contains only preview-safe keys (id, category/subcategory, skills, experience summary, city, availability, price/state). Protected fields (email, phone, CV ref, real name) are **absent by type** — locked data is never in the DOM, never CSS-hidden, never in a wider object the component "just doesn't render".
- [ ] **Separate backend response representations for locked vs unlocked:** Locked card consumes anonymous identifier + headline + skills + experience summary + city + category + backend price + locked line; unlocked card consumes full name + contact + CV download. Never CSS-blur real data into DOM.
- [ ] **Entitlement rechecked server-side per request.** Frontend refetch/gating is UX only; a stale cache must never display a purchased profile the server no longer grants. Undiscoverable-404 uniformly for unknown/hidden/unentitled preview, full-profile, and CV paths.
- [ ] **Secrets:** Razorpay secret and webhook secret server-only, never in bundle/logs/source. Public `key_id` delivery **UNRESOLVED** (§10) — build integration point, do not invent or embed a key.
- [ ] **No PII/CV in logs, analytics, toasts, or error reports.** Log ids/references only; never CV text, contact details, OTP codes, or form payloads. Error surfaces show server `message`, not raw payloads.
- [ ] **Storage keys never rendered** and never used as authority (session cookie only, §3).
- [ ] **Historical snapshot display:** receipts show order snapshot amounts/labels forever; later price/config changes never rewrite displayed history.
- [ ] **Admin mutations audit-visible:** every create/retire/assign/refund-decision/settings save surfaces its server-confirmed result and invalidates audit queries (§6.5).
- [ ] No `dangerouslySetInnerHTML` of server/user content; all user text rendered as text. No `eval`/inline handlers in ported code.
- [ ] Route guards and hidden UI are UX only; backend authorization is authoritative (`ARCHITECTURE.md` §12.5).

### 8.8 Testing architecture

| Layer | Scope (minimum) | Status |
|---|---|---|
| Unit (Vitest + RTL, PROPOSED) | Component states incl. locked `CandidateCard` (asserts protected keys absent), `StatusPill` tones, `OtpInput` keyboard/paste, `can(perm)` rendering matrix, `MoneyText` paise→₹ (no float drift) | PROPOSED |
| Integration (mocked `lib/api`) | Envelope mapping (inline + summary, focus), 409 `price_changed`, 401→login-with-next, CSRF-403 re-bootstrap + retry-once (no retry for permission-403), 429 state, pagination, idempotency-key lifecycle mock | PROPOSED |
| Contract | **Whitelist shape test:** preview/search payload keys exactly equal the allowed set — fixture fails if a protected key ever appears; checkout response assumes no secret/key_id field | PROPOSED |
| E2E (Playwright, PROPOSED) | register→OTP→login; employee CV→extract→review→confirm (+failed-manual branch); employer search→preview→cart→price-change-confirm→checkout→**verified unlock only after purchases refetch**→CV download (+unavailable state); deletion request→OTP→grace→cancel; **subadmin denied states** (403 vague, disabled-with-reason, no bulk bar, no board/inspector); session-expiry mid-flow | PROPOSED |
| A11y gates | Per §8.5: keyboard walkthrough, axe CI pass, SR pass on critical flows, responsive widths — a screen is not done without its recorded pass | PROPOSED |

**Critical scenario map:**
- Register → OTP → login (account-enumeration-safe at every step).
- Employee CV upload → extraction → review → confirm (+ failed-manual branch).
- Employer search → preview (whitelist only) → cart → price-change confirm → checkout → **verified unlock only after purchases refetch** → CV download (+ unavailable state).
- Deletion request → OTP → 31-day grace → cancel.
- Subadmin denied states: 403 vague, disabled-with-reason, no bulk bar, no board/inspector.
- Session expiry mid-flow → login with sanitized `next`.

Negative authorization/privacy cases are first-class: wrong-role direct URL, unentitled full-profile/CV access, locked-DOM leakage — all must fail closed in e2e.

### 8.9 Observability

Frontend logs and error reports carry **IDs/references only** — never CV contents, contact details, OTPs, secrets, or session identifiers. Correlate via request IDs where the backend supplies them.

### 8.11 Overlay focus-management contract (Modal, Drawer, ConfirmationDialog)

- Every overlay traps focus inside its content while open; the triggering element regains focus on close.
- Escape closes every overlay; backdrop click closes drawers/modals (ConfirmationDialog requires explicit confirm/cancel, not backdrop-dismiss).
- Focus return is tested per overlay instance, not inherited from another overlay's pass.
- No overlay may render protected candidate data (PreviewCandidate whitelist applies to any candidate shown inside an overlay).
- Destructive confirmations (deletion, ban, price retire, refund decision) use ConfirmationDialog with an explicit confirm button and an explicit cancel; no auto-submit on mount.

### 8.10 Security checklist rationale (why each control)

- **Whitelist types:** prevents accidental rendering of protected fields even if a wider response is fetched.
- **Separate locked/unlocked representations:** eliminates CSS-blur leakage paths for protected data.
- **Server-side entitlement per request:** client cache can be stale; only the server can authorize protected access.
- **Server-only Razorpay secrets:** browser compromise must not expose `key_secret`/webhook secret.
- **No `dangerouslySetInnerHTML`/`eval`:** eliminates XSS vectors from user/server content.
- **Storage keys not authority:** session cookie is the only authority; `localStorage` holds preferences only.
- **Vague E301/E201/E202:** prevents account, permission, and resource enumeration.
- **No client-computed totals:** prevents client-side price manipulation from affecting charges.

---

## 9. Build sequence (Phases 9.1–9.14) + Definition of Done

Maps 1:1 to `IMPLEMENTATION_PLAN.md` §14 Phase 9 tasks. G9 (client design approval) must clear before 9.1 starts.

**G9 gate preconditions (all must hold before 9.1):**
- Client design approved in writing; wireframes in `docs/design/pages/` are the authoritative UI source.
- Stack decisions in §1.1 approved; every §1.2 dependency approved individually before install.
- No `client/` app code exists yet; `client/` remains the stock Vite starter (react + react-dom only).
- `ARCHITECTURE.md` §11.3 endpoint catalogue is the sole backend-contract source; nothing outside it is implemented or mocked.

| Phase | Task | Exit criteria |
|---|---|---|
| 9.1 | Recreate frontend with approved Vite/React/TS stack | Scaffold builds; `strict` type check clean; no undeclared deps |
| 9.2 | Shared shell, routing, layouts, forms, feedback, data-fetching primitives | `AppShell`, `AuthContext`, `can()`, `apiClient`, `StateViews`, toast all render states; guards redirect correctly |
| 9.3 | Public pages: registration, OTP, login, password reset | All auth flows render; 401 vague copy; enumeration-safe OTP; 404 |
| 9.4 | Employee: profile, CV upload, extraction review, confirm, versions, preferences, support, settings | Four states per screen; whitelist types; deletion grace OTP flow |
| 9.5 | Catalog/pricing admin + platform settings | Permission-gated; disabled-with-reason; audit surface |
| 9.6 | Discovery, previews, filters, cart | Whitelist preview; URL-synced filters; cart with server totals |
| 9.7 | Razorpay checkout + payment status | Focus mode; idempotency key; 409 price change; verifying states; unlock only after purchases refetch |
| 9.8 | Purchased profiles, protected views, CV downloads, history | Entitlement rechecked per request; download audited; unavailable state |
| 9.9 | Admin dashboards, user/employee management, permission groups, tickets, audit, refunds | Parameterized admin set; superadmin badges; matrix roving tabindex |
| 9.10 | Role/permission-aware navigation (UX only) | Nav-builder algorithm; no authorization in UI |
| 9.11 | Deployment, CI, container/build wiring, API proxy/routing | Vercel build reproducible; `/api/*` rewrite |
| 9.12 | Playwright E2E journeys + negative authorization/privacy cases | Critical paths green; negative cases fail closed |
| 9.13 | Responsive + accessibility verification | 360/390/768/1024/1280; keyboard + axe + SR passes recorded |
| 9.14 | Cross-browser, error/loading/empty states, session-expiry testing | All states rendered; 401/403/404-collapsed behave per §4.5 |

**Component-family rollout order (within phases):** atoms (§5.1) → molecules (§5.2) → organisms (§5.3) → templates (§5.4) → pages (§5.5). Privacy-critical families (`CandidateCard` locked vs unlocked, `EntitlementBadge`, `PriceChangedModal`, `VerifyingPayment`) are reviewed against §8.7 before any page using them exits its phase.

### Per-screen Definition of Done checklist

- [ ] All applicable states rendered: loading (skeleton) · empty vs zero-results · error (inline + summary bound to server fields) · success · disabled/permission-denied where applicable (§4).
- [ ] Errors bound to live `{code,message,fields}` envelope; no E-code rendered; input preserved.
- [ ] a11y checks recorded for that screen (§8.5 methods) — not inherited from another screen's pass.
- [ ] No invented fields/tokens: every displayed value traces to §7.1 binding or is generic copy.
- [ ] Contract tests green (whitelist shape where preview-like; §8.8); relevant e2e path green.
- [ ] No raw hex in components; tokens only (§1). No notifications surface (frozen rule).
- [ ] Blockers relevant to that screen resolved in §10, or screen explicitly marked interim.

### Phase entry/exit discipline

- A phase starts only when its upstream dependencies (§9.1→9.14 chain) are complete and G9 has cleared.
- Exit criteria are recorded with actual commands and results; a green build alone is not phase completion (`IMPLEMENTATION_PLAN.md` §1.1).
- Unresolved §10 blockers relevant to a phase keep its screens interim until cleared.

---

## 10. UNRESOLVED blockers (affected screens blocked until cleared)

| Blocker | Blocks (routes/screens) | Interim rule |
|---|---|---|
| Razorpay public `key_id` delivery contract | `/employer/checkout` | Build integration point; show verifying/error states; do not embed or invent a key |
| Employer dashboard aggregate endpoint | `/employer` KPIs | Next-step-first home without invented aggregates |
| Company-profile endpoint scope | `/employer/company` onboarding steps | Account-first flow; steps deferred to contextual prompts |
| Admin-wide (all-employer) orders scope | `/admin/orders` cross-employer view | Permission-scoped view only |
| Audit-log export endpoint/format | `/admin/audit` export control | No export action (superadmin control hidden/disabled until resolved) |
| Ticket-attachment download endpoint | Ticket pages `AttachmentList` download | Metadata + disabled-with-reason download |
| OQ-028 ML confidence bands/override audit | `MLReviewPanel`, any confidence display | **Confidence % forbidden** — suggestion label only |
| OQ-013 CV/resume/audit retention | Retention copy in UI | Generic copy; no invented retention promises |
| OQ-029 Terms/Privacy legal text | `/terms`, `/privacy` beyond skeletons | Draft skeletons only; no invented legal copy |
| Envelope → E-code mapping | All error surfaces (§6.1) | Render `message` + field copy; never render codes; no hardcoded mapping |

**Resolution procedure:** when a blocker clears, update this table, the §7.1 binding table, and — if the contract changed — `WIREFRAME_GUIDE.md`'s unresolved list in the same change. Screens touching a blocker may be ported with interim generic states but must not be reported done.

---

## Verification checklist (to be executed at port time, not now)

- [ ] Every `docs/design/*.md` path cited in this file exists (`DESIGN_SYSTEM.md`, `SAAS_UI_POLICY.md`, `WIREFRAME_GUIDE.md`, `REFERENCES.md`, `design-suggestion.md`).
- [ ] No dependency is claimed installed; `client/package.json` has `react` + `react-dom` only.
- [ ] No accessibility conformance is claimed; every WCAG item in §8.5 is unchecked/negative.
- [ ] No backend endpoint invented outside `ARCHITECTURE.md` §11.3; unverified items marked UNRESOLVED.
- [ ] Word count ~1200+; line count ~1200+.
