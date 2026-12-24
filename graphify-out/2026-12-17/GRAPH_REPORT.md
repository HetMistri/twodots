# Graph Report - twodots  (2026-12-17)

## Corpus Check
- 85 files · ~146,878 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: (none) 6, .example 1, .conf 1)

## Summary
- 564 nodes · 734 edges · 63 communities (32 shown, 31 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 25 edges (avg confidence: 0.9)
- Token cost: 83,433 input · 2,668 output

## Graph Freshness
- Built from commit: `12d2513c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Client Package Dependencies
- django_db
- seed.py
- celery.py
- test_core_primitives.py
- postgres
- test_phase0.py
- NPM Scripts
- Twodots — Design Suggestions (SaaS Alignment)
- Django URL Routing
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
- Twodots Wireframes — Guide
- permissions.py
- redis

## God Nodes (most connected - your core abstractions)
1. `compilerOptions` - 18 edges
2. `compilerOptions` - 15 edges
3. `Category` - 13 edges
4. `Twodots — Design Suggestions (SaaS Alignment)` - 12 edges
5. `TimeStampedModel` - 12 edges
6. `minio` - 11 edges
7. `Subcategory` - 10 edges
8. `ProfilePrice` - 10 edges
9. `api` - 10 edges
10. `Twodots SaaS UI/UX Policy — Design System & Page Architecture` - 9 edges

## Surprising Connections (you probably didn't know these)
- `Known gaps in this prototype (not redesigned here)` --references--> `EmployerProfile`  [INFERRED]
  docs/design/WIREFRAME_GUIDE.md → server/apps/employers/models.py
- `Hero Image` --conceptually_related_to--> `Design System`  [INFERRED]
  client/src/assets/hero.png → docs/design/DESIGN_SYSTEM.md
- `@vitejs/plugin-react@^6.3.0` --declares--> `@vitejs/plugin-react`  [EXTRACTED]
  client/package.json → client/README.md
- `Phase 0 Progress Log` --references--> `core.UploadIntent`  [INFERRED]
  phase_0_progress.md → docs/ARCHITECTURE.md
- `Implementation Plan` --references--> `Phase 0 Progress Log`  [INFERRED]
  docs/IMPLEMENTATION_PLAN.md → phase_0_progress.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **ML CV Extraction Workflow** — employees_employeeprofile, core_uploadintent, docs_business_rules [EXTRACTED 0.90]
- **Recruitment Workflow** — twodots_platform, ml_cv_extraction, razorpay_integration [EXTRACTED 0.90]
- **Financial Integrity Flow** — pricing_profileprice, payments_order, discovery_purchaseentitlement [EXTRACTED 0.95]
- **Icon Sprite Sheet Symbols** — client_public_icons_icon_sprite_sheet, client_public_icons_bluesky_icon, client_public_icons_discord_icon, client_public_icons_documentation_icon, client_public_icons_github_icon, client_public_icons_social_icon, client_public_icons_x_icon [EXTRACTED 1.00]
- **Core Documentation Suite** — agents, docs_project, docs_business_rules, docs_architecture, docs_implementation_plan, docs_open_questions [EXTRACTED 1.00]

## Communities (63 total, 31 thin omitted)

### Community 0 - "Client Package Dependencies"
Cohesion: 0.05
Nodes (43): dependencies, react@^19.3.1, react-dom@^19.3.1, devDependencies, oxlint@^1.94.0, @types/node@^26.6.6, @types/react@^19.3.0, @types/react-dom@^19.3.0 (+35 more)

### Community 1 - "django_db"
Cohesion: 0.10
Nodes (13): Migration, Migration, _check_name(), Subcategory, Meta, TimeStampedModel, Meta, Migration (+5 more)

### Community 2 - "seed.py"
Cohesion: 0.08
Nodes (9): SubadminProfileAdmin, UserAdmin, Command, SubadminProfile, Meta, User, Meta, Role (+1 more)

### Community 3 - "celery.py"
Cohesion: 0.09
Nodes (5): record_audit(), main(), task_failure_handler(), task_postrun_handler(), task_prerun_handler()

### Community 4 - "test_core_primitives.py"
Cohesion: 0.12
Nodes (25): Category, Meta, ValidationError, format_inr_paise(), paise_to_rupees(), rupees_to_paise(), sniff_mime_type(), validate_cv_extension() (+17 more)

### Community 5 - "postgres"
Cohesion: 0.08
Nodes (30): MINIO_ROOT_PASSWORD, MINIO_ROOT_USER, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test (+22 more)

### Community 6 - "test_phase0.py"
Cohesion: 0.09
Nodes (20): Skill, Meta, cleanup_expired_uploads(), health_check_task(), send_notification_email(), ProfilePrice, Meta, _run_prod_setup() (+12 more)

### Community 7 - "NPM Scripts"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 8 - "Twodots — Design Suggestions (SaaS Alignment)"
Cohesion: 0.09
Nodes (21): 0. Prototype intent — read this first, 10. Decision log, 1. Findings at a glance, 2. Review guidance: what to judge, what to ignore, 3. Missing screens — build during development (prototype additions optional), 4.1 Admin: Subadmin (9) + Superadmin (10) → one `/admin/*`, 4.2 Support ×4 → one tickets component, 4.3 Settings ×4 → shared shell, role sections (+13 more)

### Community 9 - "Django URL Routing"
Cohesion: 0.16
Nodes (9): ConflictError, custom_exception_handler(), _detail_message(), _error_body(), _normalize_fields(), NotFoundError, PaymentError, PermissionDeniedError (+1 more)

### Community 10 - "storage.py"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 11 - "TSConfig Project References"
Cohesion: 0.14
Nodes (5): ApiHealthzView, ApiRootView, healthz(), healthz_payload(), _ErrorView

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
Cohesion: 0.23
Nodes (12): build, build, context, dockerfile, build, build, command, container_name (+4 more)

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

### Community 54 - "Twodots Wireframes — Guide"
Cohesion: 0.14
Nodes (10): Design decisions (why it looks the way it does), File inventory, How to navigate, Known gaps in this prototype (not redesigned here), Open decisions honoured (not invented), Porting to React, Responsive & overflow contract, Twodots Wireframes — Guide (+2 more)

### Community 59 - "permissions.py"
Cohesion: 0.25
Nodes (5): HasNamedPermission, IsEmployee, IsEmployer, IsRole, IsSuperadmin

### Community 60 - "redis"
Cohesion: 0.25
Nodes (8): command, container_name, image, networks, ports, restart, volumes, redis

## Knowledge Gaps
- **32 isolated node(s):** `Oxc`, `React Compiler`, `SWC`, `Type-Aware Lint Rules`, `Main Module Entry (/src/main.tsx)` (+27 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 292 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `services` connect `GitHub Icon Symbol` to `postgres`, `base.py`, `Social Profile Icon`, `Vite Logo`, `Django Package Init`, `Discord Icon Symbol`, `redis`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Category` (e.g. with `Command` and `test_profile_price_zero_and_negative_messages()`) actually correct?**
  _`Category` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Oxc`, `React Compiler`, `SWC` to the rest of the system?**
  _32 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Client Package Dependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.05176470588235294 - nodes in this community are weakly interconnected._
- **Why does `EmployerProfile` connect `Twodots Wireframes — Guide` to `django_db`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `django_db` be split into smaller, more focused modules?**
  _Cohesion score 0.0957983193277311 - nodes in this community are weakly interconnected._
- **Why does `TimeStampedModel` connect `django_db` to `Twodots Wireframes — Guide`, `test_core_primitives.py`, `test_phase0.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._