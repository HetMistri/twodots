# Graph Report - twodots  (2026-12-15)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 473 nodes · 613 edges · 53 communities (28 shown, 25 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 31 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `16f7c7ed`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Client Package Dependencies
- App TypeScript Config
- Node TypeScript Config
- React App Entry & Assets
- minio
- postgres
- User
- NPM Scripts
- Logo & Hero Assets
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
- Documentation Icon Symbol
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

## God Nodes (most connected - your core abstractions)
1. `compilerOptions` - 18 edges
2. `ValidationError` - 17 edges
3. `compilerOptions` - 15 edges
4. `api` - 10 edges
5. `minio` - 10 edges
6. `Command` - 9 edges
7. `Category` - 9 edges
8. `Skill` - 9 edges
9. `Subcategory` - 9 edges
10. `ProfilePrice` - 9 edges

## Surprising Connections (you probably didn't know these)
- `Hero Image` --conceptually_related_to--> `Design System`  [INFERRED]
  client/src/assets/hero.png → docs/design/DESIGN_SYSTEM.md
- `@vitejs/plugin-react@^6.3.0` --declares--> `@vitejs/plugin-react`  [EXTRACTED]
  client/package.json → client/README.md
- `Phase 0 Progress Log` --references--> `core.UploadIntent`  [INFERRED]
  phase_0_progress.md → docs/ARCHITECTURE.md
- `Implementation Plan` --references--> `Phase 0 Progress Log`  [INFERRED]
  docs/IMPLEMENTATION_PLAN.md → phase_0_progress.md
- `ML runtime dependencies` --references--> `ML CV Extraction`  [INFERRED]
  server/requirements-ml.txt → docs/design/wireframe.html

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **ML CV Extraction Workflow** — employees_employeeprofile, core_uploadintent, docs_business_rules [EXTRACTED 0.90]
- **Recruitment Workflow** — twodots_platform, ml_cv_extraction, razorpay_integration [EXTRACTED 0.90]
- **Financial Integrity Flow** — pricing_profileprice, payments_order, discovery_purchaseentitlement [EXTRACTED 0.95]
- **Icon Sprite Sheet Symbols** — client_public_icons_icon_sprite_sheet, client_public_icons_bluesky_icon, client_public_icons_discord_icon, client_public_icons_documentation_icon, client_public_icons_github_icon, client_public_icons_social_icon, client_public_icons_x_icon [EXTRACTED 1.00]
- **Core Documentation Suite** — agents, docs_project, docs_business_rules, docs_architecture, docs_implementation_plan, docs_open_questions [EXTRACTED 1.00]

## Communities (53 total, 25 thin omitted)

### Community 0 - "Client Package Dependencies"
Cohesion: 0.05
Nodes (43): dependencies, react@^19.3.1, react-dom@^19.3.1, devDependencies, oxlint@^1.94.0, @types/node@^26.6.6, @types/react@^19.3.0, @types/react-dom@^19.3.0 (+35 more)

### Community 1 - "App TypeScript Config"
Cohesion: 0.06
Nodes (15): Migration, Migration, cleanup_expired_uploads(), health_check_task(), send_notification_email(), Migration, _ErrorView, test_api_healthz() (+7 more)

### Community 2 - "Node TypeScript Config"
Cohesion: 0.09
Nodes (16): SubadminProfileAdmin, UserAdmin, Command, SubadminProfile, Meta, Category, Meta, Skill (+8 more)

### Community 3 - "React App Entry & Assets"
Cohesion: 0.08
Nodes (6): record_audit(), main(), debug_task(), task_failure_handler(), task_postrun_handler(), task_prerun_handler()

### Community 4 - "minio"
Cohesion: 0.16
Nodes (18): ValidationError, format_inr_paise(), paise_to_rupees(), rupees_to_paise(), validate_cv_extension(), validate_cv_mime_type(), validate_file_size(), test_format_inr_paise() (+10 more)

### Community 5 - "postgres"
Cohesion: 0.10
Nodes (26): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, interval, retries, test, timeout, healthcheck (+18 more)

### Community 6 - "User"
Cohesion: 0.12
Nodes (8): User, Meta, Role, HasNamedPermission, IsEmployee, IsEmployer, IsRole, IsSuperadmin

### Community 7 - "NPM Scripts"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 8 - "Logo & Hero Assets"
Cohesion: 0.12
Nodes (18): MINIO_BUCKET, MINIO_ROOT_PASSWORD, MINIO_ROOT_USER, command, container_name, environment, image, container_name (+10 more)

### Community 9 - "Django URL Routing"
Cohesion: 0.17
Nodes (7): ConflictError, custom_exception_handler(), _error_body(), NotFoundError, PaymentError, PermissionDeniedError, TwodotsError

### Community 10 - "storage.py"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 11 - "TSConfig Project References"
Cohesion: 0.17
Nodes (4): ApiHealthzView, ApiRootView, healthz(), healthz_payload()

### Community 12 - "views.py"
Cohesion: 0.13
Nodes (14): accounts.User, Hero Image, core.UploadIntent, discovery.PurchaseEntitlement, Technical Architecture, Business Rules, Design System, UI Wireframe (+6 more)

### Community 13 - "Bluesky Icon"
Cohesion: 0.14
Nodes (4): AccountsConfig, CatalogConfig, CoreConfig, PricingConfig

### Community 14 - "Discord Icon"
Cohesion: 0.27
Nodes (10): depends_on, depends_on, minio, postgres, redis, condition, depends_on, condition (+2 more)

### Community 15 - "os"
Cohesion: 0.31
Nodes (4): generate_presigned_download_url(), generate_presigned_upload_url(), get_s3_client(), PresignedUpload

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
Cohesion: 0.53
Nodes (6): build, build, context, dockerfile, build, build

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

## Knowledge Gaps
- **32 isolated node(s):** `Oxc`, `React Compiler`, `SWC`, `Type-Aware Lint Rules`, `Main Module Entry (/src/main.tsx)` (+27 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 236 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `services` connect `GitHub Icon Symbol` to `postgres`, `Logo & Hero Assets`, `base.py`, `Social Profile Icon`, `Vite Logo`, `Django Package Init`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `ValidationError` (e.g. with `SubadminProfile` and `.clean()`) actually correct?**
  _`ValidationError` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Oxc`, `React Compiler`, `SWC` to the rest of the system?**
  _32 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Client Package Dependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.05176470588235294 - nodes in this community are weakly interconnected._
- **Why does `ValidationError` connect `minio` to `Django URL Routing`, `Node TypeScript Config`, `App TypeScript Config`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `App TypeScript Config` be split into smaller, more focused modules?**
  _Cohesion score 0.06025369978858351 - nodes in this community are weakly interconnected._
- **Why does `User` connect `User` to `Node TypeScript Config`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._