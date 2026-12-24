# Graph Report - twodots  (2026-12-23)

## Corpus Check
- 93 files · ~155,091 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 6, .example 1, .conf 1)

## Summary
- 635 nodes · 944 edges · 63 communities (33 shown, 30 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 121 edges (avg confidence: 0.94)
- Token cost: 83,433 input · 2,668 output

## Graph Freshness
- Built from commit: `28d831e9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Client Package Dependencies
- django_db
- Twodots — Engineering Context
- celery.py
- test_core_primitives.py
- postgres
- test_phase0.py
- NPM Scripts
- Twodots — Design Suggestions (SaaS Alignment)
- 4.1 `apps.core`
- storage.py
- TSConfig Project References
- views.py
- Bluesky Icon
- Discord Icon
- os
- base.py
- .oxlintrc.json
- Social Profile Icon
- Vite Logo
- Django Package Init
- tsconfig.json
- Bluesky Icon Symbol
- Discord Icon Symbol
- Twodots SaaS UI/UX Policy — Design System & Page Architecture
- GitHub Icon Symbol
- Icon Sprite Sheet
- Social Profile Icon Symbol
- X (Twitter) Icon Symbol
- core/__init__.py
- accounts/__init__.py
- commands/__init__.py
- management/__init__.py
- accounts/migrations/__init__.py
- catalog/__init__.py
- catalog/migrations/__init__.py
- core/__init__.py
- apps/__init__.py
- pricing/__init__.py
- pricing/migrations/__init__.py
- Development dependencies
- test_phase0_remediation.py
- minio-init
- User
- Twodots Wireframes — Guide

## God Nodes (most connected - your core abstractions)
1. `4.1 `apps.core`` - 31 edges
2. `ProfilePrice` - 24 edges
3. `ValidationError` - 20 edges
4. `Twodots — Engineering Context` - 20 edges
5. `compilerOptions` - 18 edges
6. `EmployeeProfile` - 17 edges
7. `User` - 15 edges
8. `compilerOptions` - 15 edges
9. `Category` - 14 edges
10. `Subcategory` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Known gaps in this prototype (not redesigned here)` --references--> `EmployerProfile`  [INFERRED]
  docs/design/WIREFRAME_GUIDE.md → server/apps/employers/models.py
- `17. Verification performed (executed)` --references--> `ProfilePrice`  [INFERRED]
  docs/ENGINEERING_CONTEXT.md → server/apps/pricing/models.py
- `3.2 DRF / auth / security settings (verified)` --references--> `TwodotsPagination`  [INFERRED]
  docs/ENGINEERING_CONTEXT.md → server/apps/core/pagination.py
- `1. Architecture overview` --references--> `User`  [INFERRED]
  docs/ENGINEERING_CONTEXT.md → server/apps/accounts/models.py
- `4.1 `apps.core`` --references--> `ValidationError`  [INFERRED]
  docs/ENGINEERING_CONTEXT.md → server/apps/core/exceptions.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **ML CV Extraction Workflow** — employees_employeeprofile, core_uploadintent, docs_business_rules [EXTRACTED 0.90]
- **Recruitment Workflow** — twodots_platform, ml_cv_extraction, razorpay_integration [EXTRACTED 0.90]
- **Financial Integrity Flow** — pricing_profileprice, payments_order, discovery_purchaseentitlement [EXTRACTED 0.95]
- **Icon Sprite Sheet Symbols** — client_public_icons_icon_sprite_sheet, client_public_icons_bluesky_icon, client_public_icons_discord_icon, client_public_icons_documentation_icon, client_public_icons_github_icon, client_public_icons_social_icon, client_public_icons_x_icon [EXTRACTED 1.00]
- **Core Documentation Suite** — agents, docs_project, docs_business_rules, docs_architecture, docs_implementation_plan, docs_open_questions [EXTRACTED 1.00]

## Communities (63 total, 30 thin omitted)

### Community 0 - "Client Package Dependencies"
Cohesion: 0.05
Nodes (44): dependencies, react@^19.3.1, react-dom@^19.3.1, devDependencies, oxlint@^1.94.0, @types/node@^26.6.6, @types/react@^19.3.0, @types/react-dom@^19.3.0 (+36 more)

### Community 1 - "django_db"
Cohesion: 0.09
Nodes (15): Migration, Migration, Migration, Migration, deactivate_subcategories_on_category_delete(), TimeStampedModel, Meta, Migration (+7 more)

### Community 2 - "Twodots — Engineering Context"
Cohesion: 0.10
Nodes (20): 11.1 OQ-022 — Candidate preview API (recommended decision), 11.2 OQ-023 — Vercel rewrite, sessions, CSRF and ALB, 11.3 Permission catalogue, 11.4 E-code error contract mapping, 11.5 Design-system token ownership, 11. Phase 1 readiness decisions (G1), 12.1 OQ-015 — Email backend (recommended decision), 12.2 OQ-029 — Terms and Privacy (recommended decision) (+12 more)

### Community 3 - "celery.py"
Cohesion: 0.09
Nodes (4): main(), task_failure_handler(), task_postrun_handler(), task_prerun_handler()

### Community 4 - "test_core_primitives.py"
Cohesion: 0.13
Nodes (23): ValidationError, format_inr_paise(), paise_to_rupees(), rupees_to_paise(), sniff_mime_type(), validate_cv_extension(), validate_cv_mime_type(), validate_file_size() (+15 more)

### Community 5 - "postgres"
Cohesion: 0.06
Nodes (38): MINIO_ROOT_PASSWORD, MINIO_ROOT_USER, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test (+30 more)

### Community 6 - "test_phase0.py"
Cohesion: 0.07
Nodes (16): cleanup_expired_uploads(), health_check_task(), send_notification_email(), _ErrorView, _run_prod_setup(), test_api_root(), test_cors_disabled_by_default(), test_create_superuser_role() (+8 more)

### Community 7 - "NPM Scripts"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 8 - "Twodots — Design Suggestions (SaaS Alignment)"
Cohesion: 0.09
Nodes (21): 0. Prototype intent — read this first, 10. Decision log, 1. Findings at a glance, 2. Review guidance: what to judge, what to ignore, 3. Missing screens — build during development (prototype additions optional), 4.1 Admin: Subadmin (9) + Superadmin (10) → one `/admin/*`, 4.2 Support ×4 → one tickets component, 4.3 Settings ×4 → shared shell, role sections (+13 more)

### Community 9 - "4.1 `apps.core`"
Cohesion: 0.08
Nodes (23): 10. Known drift between target design and implementation, 18. Issue register, 4.1 `apps.core`, 6. Authentication and authorization (current state), 7. Implemented business capabilities and gaps, record_audit(), ConflictError, custom_exception_handler() (+15 more)

### Community 10 - "storage.py"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 11 - "TSConfig Project References"
Cohesion: 0.14
Nodes (4): 4.5 URL routing (actual), ApiRootView, healthz(), healthz_payload()

### Community 12 - "views.py"
Cohesion: 0.13
Nodes (14): accounts.User, Hero Image, core.UploadIntent, discovery.PurchaseEntitlement, Technical Architecture, Business Rules, Design System, UI Wireframe (+6 more)

### Community 13 - "Bluesky Icon"
Cohesion: 0.11
Nodes (6): AccountsConfig, CatalogConfig, CoreConfig, EmployeesConfig, EmployersConfig, PricingConfig

### Community 14 - "Discord Icon"
Cohesion: 0.27
Nodes (10): depends_on, depends_on, minio, postgres, redis, condition, depends_on, condition (+2 more)

### Community 15 - "os"
Cohesion: 0.15
Nodes (5): Command, generate_presigned_download_url(), generate_presigned_upload_url(), get_s3_client(), PresignedUpload

### Community 16 - "base.py"
Cohesion: 0.25
Nodes (8): command, container_name, environment, networks, ports, restart, volumes, api

### Community 17 - ".oxlintrc.json"
Cohesion: 0.25
Nodes (8): Color Description UI, NexaVerse Dashboard Reference, Brand Color Palette, Recruitment platform wireframe, ML CV Extraction, Razorpay Payment Integration, ML runtime dependencies, Core runtime dependencies

### Community 18 - "Social Profile Icon"
Cohesion: 0.29
Nodes (7): command, container_name, environment, networks, restart, volumes, beat

### Community 19 - "Vite Logo"
Cohesion: 0.29
Nodes (7): container_name, depends_on, networks, ports, restart, volumes, client

### Community 20 - "Django Package Init"
Cohesion: 0.29
Nodes (7): worker, command, container_name, environment, networks, restart, volumes

### Community 21 - "tsconfig.json"
Cohesion: 0.29
Nodes (7): volumes, mediafiles, minio_data, model_cache, postgres_data, redis_data, staticfiles

### Community 22 - "Bluesky Icon Symbol"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

### Community 23 - "Discord Icon Symbol"
Cohesion: 0.48
Nodes (7): build, build, context, dockerfile, build, build, build

### Community 24 - "Twodots SaaS UI/UX Policy — Design System & Page Architecture"
Cohesion: 0.20
Nodes (9): 1. Governing principles, 2. Data-view policies (how collections are browsed), 3. Page archetypes (structural philosophies), 4. Cross-page behaviours, 5. Accessibility & trust baselines (release blockers), 6. Governance gates (before shipping a screen), 7. Applied in this pass (traceability), 8. Error messages — traceable, and vague where it matters (+1 more)

### Community 25 - "GitHub Icon Symbol"
Cohesion: 0.40
Nodes (4): networks, twodots_network, services, driver

### Community 26 - "Icon Sprite Sheet"
Cohesion: 0.50
Nodes (3): headers, rewrites, $schema

### Community 27 - "Social Profile Icon Symbol"
Cohesion: 0.67
Nodes (3): Client HTML Entry Point, Main Module Entry (/src/main.tsx), Root Mount Point (#root)

### Community 28 - "X (Twitter) Icon Symbol"
Cohesion: 0.67
Nodes (3): Favicon Lightning Mark, React Logo, Vite Logo

### Community 53 - "test_phase0_remediation.py"
Cohesion: 0.17
Nodes (18): 9. Phase 0 remediation audit (A1-A11), EmployeeProfile, JobStatus, Meta, ProfilePrice, Meta, _now(), test_api_v1_healthz_removed() (+10 more)

### Community 54 - "minio-init"
Cohesion: 0.40
Nodes (5): command, container_name, environment, networks, minio-init

### Community 59 - "User"
Cohesion: 0.06
Nodes (25): 13. Task-level prerequisites (Phase 1 tasks 1.1-1.12), 1. Architecture overview, 2. Repository layout and module responsibilities, 4.2 `apps.accounts`, 4.3 `apps.catalog` / `apps.pricing`, 4.4 `apps.employees` / `apps.employers`, 4. Backend application inventory (verified), 8. Database and data model (implemented) (+17 more)

### Community 60 - "Twodots Wireframes — Guide"
Cohesion: 0.22
Nodes (8): Design decisions (why it looks the way it does), File inventory, How to navigate, Known gaps in this prototype (not redesigned here), Open decisions honoured (not invented), Porting to React, Responsive & overflow contract, Twodots Wireframes — Guide

## Knowledge Gaps
- **32 isolated node(s):** `Oxc`, `React Compiler`, `SWC`, `Type-Aware Lint Rules`, `Main Module Entry (/src/main.tsx)` (+27 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 317 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Twodots — Engineering Context` connect `Twodots — Engineering Context` to `Client Package Dependencies`, `4.1 `apps.core``, `User`, `test_phase0_remediation.py`?**
  _High betweenness centrality (0.137) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `4.1 `apps.core`` (e.g. with `record_audit()` and `ConflictError`) actually correct?**
  _`4.1 `apps.core`` has 30 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Oxc`, `React Compiler`, `SWC` to the rest of the system?**
  _32 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Client Package Dependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.05052790346907994 - nodes in this community are weakly interconnected._
- **Why does `15. Frontend` connect `Client Package Dependencies` to `Twodots — Engineering Context`?**
  _High betweenness centrality (0.106) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `ProfilePrice` (e.g. with `17. Verification performed (executed)` and `18. Issue register`) actually correct?**
  _`ProfilePrice` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Should `django_db` be split into smaller, more focused modules?**
  _Cohesion score 0.08974358974358974 - nodes in this community are weakly interconnected._