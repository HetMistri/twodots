# ADR-0001 — Fine-tune the CV Category Matcher and, Conditionally, the Parser

**Status:** Proposed — for owner approval (not approved). Owner OQ-025 clarification and Task A offline baseline recorded 2026-12-29. No training, integration, or production deployment has been made; the max-similarity pooling aggregation fix is authorized but pending implementation in a separate task.
**Date:** 2026-12-29
**Author:** Architect (subagent)
**Deciders:** Project owner; legal/privacy; security; engineering lead
**Related:** OQ-025 (clarified 2026-12-29; §6.2), OQ-028 (open), OQ-011 (interim), OQ-013 (open), OQ-014 (resolved), D28–D30, BR-EMP-003/004, PROJECT §10, ARCHITECTURE §4.1/§8.7, `docs/OPEN_QUESTIONS.md` §5
**Task A:** Offline evaluation complete; baseline metrics recorded in §5.1. No training is authorized.
**Verification:** ML implementation state confirmed against actual repository: ML model is sentence-transformers/all-MiniLM-L6-v2 (self-hosted); PDF/DOCX parsing is deterministic; model output is draft-only pending employee confirmation; no training on CV data without explicit approval; Task A offline evaluation complete and recommends fixing chunk aggregation + catalog alignment + supervised baseline before any fine-tuning decision.
**Repository note:** `docs/test/` is untracked in git, and the repository contains no data card, license file, or checksum manifest for these datasets. Data facts below are observations from the working tree on 2026-12-29.

## 1. Problem & Constraints

### 1.1 Problem
Twodots suggests a category/subcategory to an employee from an uploaded CV using a self-hosted zero-shot MiniLM matcher. The suggestion is draft-only; the employee reviews, corrects, and confirms. The current approach is fast and taxonomy-adaptive, but may be weaker than a domain-adapted model on Twodots' CV language, category granularity, and rare categories. Fine-tuning could improve accuracy, but it introduces data-provenance, PII-memorization, fixed-taxonomy, maintenance, cost, and rollback risks. This ADR decides whether and how a bounded fine-tuning experiment is justified, not whether to deploy one.

### 1.2 Current matcher: strengths and limits
Evidence:
- `server/apps/employees/ml/matcher.py:12-14`: chunking 140 words / 25 overlap; 256-subword model limit noted.
- `matcher.py:38-103`: deterministic paragraph/sentence/line/word chunking with overlap; never logs text.
- `matcher.py:106-138`: encodes chunks and category names with mean-normalized embeddings, averages chunk embeddings, cosine similarity, softmax, returns best subcategory + confidence.
- Task A baseline (2026-12-29): the current mean-of-all-chunks aggregation regresses top-1 by −0.0829 vs a single/256-token baseline (paired bootstrap 95% CI [−0.1271, −0.0359]; mean 7.29 chunks per test document). Mean pooling remains current production behavior until the authorized max-similarity pooling fix is implemented in a separate task (pending, not implemented). See §5.1.
- `tasks.py:85-104`: calls matcher on full parsed text, stores `suggested_category`, `ml_suggested_category`, `confidence`, `ml_model_version`; catches exceptions and leaves best/confidence None (`tasks.py:92-94`), so model failure does not block the CV.
- `models.py:246-262`: draft fields and metadata are persisted; only employee-confirmed data is authoritative (see BR-EMP-004).
- `catalog/models.py:18-77`: Category/Subcategory expose `name`, `slug`, `is_active` (and parent FK); there is no `description` field. OQ-025's phrase “names + descriptions” is therefore not currently backed by a stored description field. This is a drift/ambiguity to resolve; adding descriptions is a schema/content change requiring owner approval.

Strengths: self-hosted sentence-transformers/all-MiniLM-L6-v2 (verified self-hosted, no paid API), no training, fast small-model inference, adapts to active subcategories by name, handles long CVs via chunking, deterministic failure fallback, draft-only/employee confirmation, no candidate data used for training today (no training on CV data without explicit approval). Deterministic PDF/DOCX parsing is confirmed; model output is draft-only pending employee confirmation. Task A offline evaluation complete and recommends fixing chunk aggregation + catalog alignment + supervised baseline before any fine-tuning decision.

Limits: zero-shot semantic gap; only category names (no descriptions); confidence is a softmax over similarities, not calibrated; no per-category thresholds or fallback policy (OQ-028 open); parser errors propagate into matcher input; rare classes/short/structured CVs and domain vocabulary may be weak; taxonomy changes are handled structurally but semantic coverage may be uneven; no evidence yet that fine-tuning would improve the actual Twodots workflow.

### 1.3 When fine-tuning is/isn't justified
Justified only if all of the following hold:
1. Task A shows a material, statistically robust gap on a locked, stratified test set (or repeated CV) for the real Twodots text/catalog, not just a generic benchmark.
2. A cheaper intervention (parser fix, label/description improvement, frozen-embedding head, reranker) does not close the gap.
3. The target taxonomy can be represented (mapped or label-set-aware) and admin additions/renames have a defined policy.
4. Data provenance, consent/licensing, privacy, security, and bias reviews clear the use of the external datasets.
5. Measured latency/memory/cost and offline training cost fit the approved single-EC2/Compose envelope and budget.
6. The owner approves the experiment and the acceptance criteria; OQ-028 does not require a product threshold that the experiment cannot respect.

Not justified if:
- Zero-shot is already acceptable to the owner's practical bar; fine-tuning would add risk for no meaningful gain.
- The dominant error is parser/extraction error; fix the parser/text first (the matcher cannot recover missing fields).
- The catalog is highly dynamic and the only viable model is a fixed label set that cannot represent new/renamed subcategories.
- Data is too small, imbalanced, leaked, or provenance-unclear; or the gap is driven by label noise.
- The owner/legal/security gates are not met, or the compute/cost envelope is unavailable.
- The only benefit is a benchmark metric, not employee-confirmed classification or business outcomes.

### 1.4 Hard constraints (non-negotiable)
- Security and candidate privacy first (AGENTS.md §9; PROJECT §10). No public/predictable private URLs; no CV text in logs/errors/analytics/task payloads; no unapproved external services; private storage; entitlement checks unchanged.
- No Twodots candidate CV data for training without explicit approval (BR-EMP-004:152; PROJECT §10). This ADR uses only the external datasets in `docs/test/` and explicitly forbids production Twodots CV data.
- ML output is advisory; draft-only; employee reviews/corrects/confirms; no auto-apply; employee override within the active permitted catalogue; manual fallback never blocked (D28–D30; OQ-011; BR-EMP-004).
- Only employee-confirmed category/subcategory may drive pricing; an unconfirmed ML suggestion must not be priced (BR-CAT-003/006).
- No invented confidence threshold or automatic rejection behavior; OQ-028 remains open. This ADR may propose measurement and decision criteria, not product thresholds.
- Self-hosted, no paid API; no external model/provider without approval.
- Current approved deployment is a single AWS EC2 instance running Docker Compose (D14; ARCHITECTURE:28,131; ENGINEERING_CONTEXT:65–73). ECS/Fargate is historical/superseded. Any GPU/managed-service change is an infrastructure decision requiring approval.
- Pinned ML runtime (superseded for runtime; see note below): CPU torch 2.6.0, transformers 4.49.0, sentence-transformers 4.1.0, accelerate 1.3.0 (`requirements.txt:24-29`). Fine-tuning may require additional dependencies/compute; that is a change requiring approval.
- Runtime pins note (2027-01-01): as of this date `requirements.txt` pins CPU torch 2.6.0+cpu, transformers 5.27.1, sentence-transformers 5.6.0, and accelerate 1.16.0. The 2026-12-29 pins above are historical and superseded for runtime only; ADR decision content, approval status, and history are unchanged.
- Preserve `match_categories(extracted_text, active_categories) -> (best_subcategory, confidence)` semantics unless a separate contract approves a change. It is called from `tasks.py:91` and must remain compatible with `EmployeeCV` metadata.
- Database migrations, settings, production code, and existing docs are out of scope for this ADR; any such change needs a separate contract/approval.

### 1.5 Soft constraints
- Small team, single EC2, CPU-first ML runtime; simplicity and maintainability over architectural sophistication (AGENTS.md §4).
- Prefer the smallest intervention that closes a validated gap; avoid a new service or GPU cluster by default.
- Reproducibility, observability, and rollback are required; no “black box” model swaps without version/audit.
- No speculative scalability; measure before sizing.
- Documentation must be updated only through the normal docs ownership; this ADR does not modify existing docs.

## 2. Options & Recommendation

### 2.1 Options
| Option | What is trained | Taxonomy fit | Complexity/cost | Main risks | Verdict |
|---|---|---|---|---|---|
| (a) Keep zero-shot | Nothing | Excellent: any active subcategory name | Lowest | Semantic gap, uncalibrated confidence, parser-dependent | Default; retain unless Task A shows a material gap |
| (b) Fine-tune MiniLM encoder on (text, category) pairs with a mapped label set | Encoder (+ possibly a head) | Fixed label set unless label-set-aware objective; new/renamed labels need remap/retrain | Medium-high training/inference; GPU/CPU; tuning | Fixed taxonomy, overfitting/small data, catastrophic forgetting, PII memorization, label noise | Viable experiment only with a label-set-aware variant or a stable mapped snapshot; not the default production shape |
| (c) Linear/MLP head on frozen MiniLM embeddings | Head only | Fixed label set; head can be retrained cheaply for a new mapped set | Low; fast CPU/GPU | May not fix embedding-level domain gap; still fixed labels | Recommended first experiment if fine-tuning is approved; cheap test of representation gap |
| (d) Reranker/validator (cross-encoder or bi-encoder contrastive) over (text, label) pairs | Reranker/encoder with pairwise/contrastive objective | Good: can score arbitrary active label texts; new labels work if label text is available | Medium; cross-encoder adds k forward passes; bi-encoder cheaper | More complex; hard-negative/label-noise sensitivity; latency/cost; still needs data | Recommended if the gap is fine-grained/dynamic; pair with zero-shot top-k |
| (e) Train/improve parser (skills/experience/education) | Sequence-labeling/extractive model or rules | N/A (parser outputs fields, not category) | Medium-high; data/alignment; maintenance | Needs raw text + reliable annotations; drift; PII; may not beat deterministic parser | Not appropriate now with `resume_data.csv` as-is; separate ADR/data gate if raw text + labels are obtained |

Detailed pros/cons:

- **(a) Keep zero-shot.** Pros: no training data/licensing risk, adapts to any active subcategory, simplest rollback, matches the approved OQ-025 baseline. Cons: no domain adaptation, only names (no descriptions), uncalibrated confidence, parser-dependent input. Choose when Task A shows no material gap or when data/gates are unresolved.
- **(b) Fine-tune the encoder.** Pros: can learn Twodots vocabulary/section patterns and category boundaries; may improve top-1/rare classes if data is adequate. Cons: fixed softmax head is poorly suited to a dynamic admin catalog; small/imbalanced data can overfit; fine-tuning can increase memorization; full fine-tuning may lose general semantic ability; retraining/remap is needed for label changes. Use a label-set-aware objective (contrastive/multiple-choice over label text) or restrict to a stable mapped snapshot. Partial freezing/adapters can reduce forgetting/cost but must be evaluated.
- **(c) Frozen-embedding head.** Pros: cheapest test of the representation gap; fast to train/evaluate; low memorization surface; easy rollback; can be retrained when the mapped label set changes. Cons: cannot fix embedding-level domain gap; still fixed labels; may underperform if the issue is semantic rather than decision-boundary. If it matches zero-shot, full fine-tuning may not be justified.
- **(d) Reranker/validator.** Pros: can improve fine distinctions and support arbitrary/active label texts; a cross-encoder can use interactions between CV and label; a bi-encoder contrastive model remains cheap at inference. Cons: more complexity; hard-negative/label-noise sensitivity; cross-encoder adds k forward passes (latency/cost); still needs labeled data; may not fix missing/parser-corrupted text. Use zero-shot top-k and keep the zero-shot score/fallback.
- **(e) Parser.** Pros: could improve structured fields and end-to-end quality if the deterministic rules are the bottleneck. Cons: needs raw text + reliable annotations; `resume_data.csv` lacks raw text and mixes job-requirement fields; learned extractors add drift/maintenance/PII surface; the deterministic parser is explainable and already fixed for skills/experience/education. Keep it as a separate, gated effort with a deterministic fallback and no auto-apply.

### 2.2 The dynamic/admin-configured taxonomy problem
- Twodots categories/subcategories are admin-created at runtime (`Category`/`Subcategory`). The repo contains no migration-seeded catalog and no production/live catalog; only the development seed command (`server/apps/accounts/management/commands/seed.py`) creates a small demo catalog (3 categories, 4 subcategories, 6 skills). The real label set is therefore not fixed. A conventional softmax classifier trained on 24 Kaggle categories cannot represent a newly added subcategory or a renamed label. It also may be too coarse (24 broad families) or too fine (many subcategories).
- Options: (i) fixed mapped snapshot only, with zero-shot fallback for unmapped labels; (ii) label-set-aware bi-encoder/contrastive model that scores (CV text, label text) and can encode new labels on the fly; (iii) cross-encoder reranker over zero-shot top-k, which can score any label but costs k passes; (iv) two-stage parent→child if Twodots has Category/Subcategory hierarchy and training data only has broad labels.
- Recommendation: prefer (ii)/(iv) or (d) over a fixed softmax-only classifier for production. Use (b) only as a labeled experiment with an explicit mapping and fallback. If the catalog is stable and additions are rare, a fixed head + retrain/remap may be acceptable, but that is a product decision, not an assumption.
- Output contract: current matcher returns one best Subcategory. If the true label is multi-label or parent/child, define the contract separately; do not silently change single-best behavior.

### 2.3 Recommendation
**Conditional no-train / bounded-experiment recommendation:**
1. Keep the current zero-shot matcher as the default and production fallback. Do not fine-tune or deploy now.
2. Task A baseline is complete (§5.1); complete the data/provenance/legal/security gates. Baseline metrics (zero-shot with chunking; no-chunking ablation) are recorded on a locked stratified split.
3. If Task A shows a material gap and the owner approves, run a cheap, reversible offline experiment first: (c) linear/MLP head on frozen MiniLM embeddings, using the same text/chunking representation and a mapped taxonomy snapshot. Compare against zero-shot and the no-chunking ablation.
4. If the head does not close the gap, test (b)/(d) with a label-set-aware objective (bi-encoder/contrastive or cross-encoder reranker), not a fixed 24-class softmax-only head. Keep the zero-shot model as fallback.
5. Do not train a parser now. `resume_data.csv` is not a clean raw-text/field-annotation corpus; fix parser rules/use real confirmed data and, if warranted, a separate ADR with raw text + reliable annotations + consent.
6. Any production integration requires a separate approval, canary/feature flag, model registry/version, audit, rollback, and OQ-028 alignment. This ADR authorizes an offline experiment only, and only after gates.

Why: the current approach meets the approved architecture and avoids unverified data/privacy/fixed-taxonomy risks; fine-tuning is justified only by a measured gap on the real workflow, and a label-set-aware design preserves admin-configured taxonomy.

### 2.4 Explicitly not recommended
- Training on Twodots production CVs or any candidate data without explicit approval.
- Using `resume_data.csv`'s `matched_score` as a category label or as ground truth.
- Training a parser on `resume_data.csv` as if it were raw-text/field annotations.
- Deploying a fine-tuned model or changing the output contract without a separate approval.
- Inventing confidence thresholds or auto-reject/auto-apply behavior before OQ-028.
- Assuming ECS/Fargate or GPU capacity is available; the current direction is single EC2/Compose.

## 3. Data, Provenance, License, Consent, Privacy

### 3.1 Inventory & verified observations
| Artifact | Observed size/rows | Verified structure | Claimed provenance/license | Intended use | Flags |
|---|---|---|---|---|---|
| `docs/test/Resume/Resume.csv` | 2,484 data rows; 4 cols; 54 MB; SHA-256 `816a7cd985a9a41e3ce8d1e83cb7e1beb1e854a89c1cf1fd0d75494faaa0559d` | `ID`, `Resume_str`, `Resume_html`, `Category`; 24 categories; counts 22–120; 2 duplicate `Resume_str` values (2,482 unique strings); unique IDs 2,484 | User/Kaggle metadata: CC0, scraped from livecareer.com | Matcher training/eval label source after gates | CC0 unverified; CC0 ≠ privacy consent; scraped PII; 2 duplicates |
| `docs/test/data/data/<CATEGORY>/*.pdf` | 24 folders; 2,484 PDFs; IDs match CSV; folder labels match Category 100% | PDF text vs `Resume_str` 0.96–1.00 on a 12-sample; full extraction check: 2,484/2,484 opened, 1 with 0 chars | Same Kaggle corpus (implied by ID/labels/text) | Raw-text/parser coverage, not extra training data | Same corpus, not independent; 1 low-text PDF: `BUSINESS-DEVELOPMENT/12632728.pdf` (1 page, 0 chars) |
| `docs/test/resume_data.csv` | 9,544 rows; 35 cols; 17 MB; SHA-256 `0646361818872bfc343ef59899ea8b11888abe64e95965e6c52561743bd30c60` | No raw text, no name/email/phone, no category/label; candidate-like + job-requirement fields; `matched_score` 0.0–0.97 (mean 0.6608; one zero); list-encoded fields; some empty | User/Neuralframe AI claim: curated/processed from open-source + proprietary sources with explicit consent; used at Bitfest 2025 | Not category ground truth; schema/field sanity checks only after verification; parser training not directly supported | Mixed resume/job semantics; `matched_score` likely model similarity, not human label; consent unverified; no raw text; possible PII |
| `docs/test/resume.pdf` | 1 page; 4,164 chars; SHA-256 `cef83debe3198322de9383ed1381a177ec6a34bdd4f9c7616ba572fd3936802b` | Real CV: name, email, phone, links, summary, experience | Local sample; appears to be the owner's CV | Smoke test only with explicit consent; not training/eval | PII; not representative; do not commit/use broadly |

### 3.2 Dataset-specific findings
#### 3.2.1 `Resume/Resume.csv`
- 2,484 data rows; 4 columns; 54 MB; SHA-256 `816a7cd9…`; 24 categories; counts 22–120; 2 duplicate `Resume_str` values (2,482 unique strings); unique IDs 2,484.
- User/Kaggle metadata claim: CC0, scraped from livecareer.com. Not independently verified in repo; no LICENSE/data card. `docs/test/` is untracked.
- CC0 is a copyright public-domain dedication; it does not by itself establish consent from data subjects, clear third-party/scraped-content rights, or resolve privacy/publicity/legal constraints. Legal review required.
- Use: label source for matcher experiment after provenance/legal clearance; deduplicate exact/near duplicates; do not treat as Twodots data.

#### 3.2.2 `data/data/<CATEGORY>/*.pdf`
- 24 category folders; 2,484 PDFs; every PDF stem matches a Resume.csv ID; folder label matches CSV Category for 100% of IDs; 12-sample text similarity to Resume_str 0.96–1.00.
- Full extraction check completed: **2,484/2,484 PDFs opened successfully; 1 had fewer than 200 characters** — `BUSINESS-DEVELOPMENT/12632728.pdf`, 1 page, 0 extracted characters (likely image-only/scanned or no text layer). All others had ≥200 characters. This is a coverage/quality caveat, not a label mismatch.
- Conclusion: the PDFs are effectively the same corpus as Resume.csv, not an independent dataset. Do not train on both or evaluate on PDFs after training on Resume.csv; that is leakage. Use PDFs for raw-text/parser coverage and extraction checks only; the one no-text PDF should be excluded from text-based evaluation or handled as an extraction-failure fixture.
- Use: parser/raw-text coverage, regression fixtures, and maybe parser eval if paired with reliable annotations; not extra matcher training data.

#### 3.2.3 `resume_data.csv`
- 9,544 data rows; 35 columns; 17 MB; SHA-256 `06463618…`.
- No raw CV text column; no candidate name/email/phone column; no category/label column. Fields include `career_objective` (4,740 non-empty), `skills` (9,488), `positions` (9,460), `responsibilities` (9,544), `educationaL_requirements` (9,544), `experiencere_requirement` (8,180), `age_requirement` (5,457), `skills_required` (7,843), and `matched_score` (9,544; range 0.0–0.97, mean 0.6608, one zero). Many fields are Python-list strings; some columns are empty; `job_position_name` has a BOM and 28 unique values.
- The schema mixes candidate-like fields (objective, skills, positions, companies, dates) with job-requirement-like fields (`educationaL_requirements`, `experiencere_requirement`, `age_requirement`, `skills_required`, `responsibilities.1`) plus `matched_score`. This is consistent with a paired resume–job matching table, not a clean category-labeled resume table. Row semantics must be confirmed by the provider.
- User/provider claim: curated/processed by Neuralframe AI from open-source + proprietary sources with explicit consent; used at Bitfest 2025. Treat as a provider claim, not independently verified. A demo/use at Bitfest is not by itself a training-license or consent grant.
- `matched_score` looks like a similarity/model score (0–0.97), not human ground truth. Using it as a label would be circular/unvalidated. It may be useful only as a weak/auxiliary signal after provenance and semantics are established.
- No raw text means it cannot directly supervise an end-to-end parser (text → fields). It could support schema/field-format sanity checks or, if paired with source text and reliable annotations, a separate parser experiment. Do not use it as category ground truth or as the sole parser training data.
- PII: no direct name/email/phone columns, but free-text fields can contain addresses, company names, URLs, and other identifiers; treat as PII and apply minimization/access controls.

#### 3.2.4 `resume.pdf`
- 1 page, 4,164 chars; SHA-256 `cef83deb…`; contains a real name, email, phone, LinkedIn/GitHub, summary, and experience. It appears to be the owner's CV; regardless, treat it as real PII and not a representative sample.
- Use: local smoke test only with explicit consent/approval; never training/eval data; do not commit raw text broadly; redact/aggregate if used in tests.

### 3.3 PII, memorization, bias, security
- CVs contain direct/indirect identifiers, employment history, education, addresses, and potentially sensitive inferences. Fine-tuning can increase memorization/extraction of rare strings; model inversion/extraction is a risk even without training. Mitigations: data minimization, redaction/hashing where compatible, access-controlled training environment, no public model hubs, encrypted artifacts, artifact hashing, retention/deletion, no raw text in logs/reports, PII-leak evaluations, and a preference for frozen encoders/heads that reduce memorization surface (not a guarantee).
- Differential privacy/DP-SGD is not a default; it adds complexity/utility cost and requires expert review. Do not claim anonymization unless substantiated (PROJECT:515).
- Bias/fairness: CVs may contain proxies for gender, age, nationality, ethnicity, etc.; category labels may encode historical bias. Fine-tuning can amplify disparities. Evaluate subgroup performance where lawful/appropriate, exclude protected attributes as features, review rare-class and proxy performance, and document limitations. The employee-confirmation flow reduces but does not eliminate bias risk.
- Security: isolated training environment, least privilege, no production credentials, pinned dependencies, artifact signing/access controls, no raw data in git, logging redaction, data poisoning/label-noise checks, and supply-chain review. `docs/test/` being untracked/in-repo is a risk; prefer an access-controlled data lake outside the repo for any real training use.

### 3.4 Dedup, splits, leakage
- Exact duplicates: Resume.csv has 2 duplicate `Resume_str` values; dedup or group. PDFs are the same 2,484 records by ID/text; do not double-count. `resume_data.csv` has no raw text, so cross-dataset dedup is not reliable; do not mix it until provenance/semantics are verified. `resume.pdf` is a single real CV; exclude from training/eval.
- Near-duplicate detection: MinHash/SimHash or embedding/character n-gram clustering at a threshold set by the team; group duplicates/similar CVs into the same split. Use document/person-level grouping where identity is available; otherwise text-similarity clusters.
- Split strategy (define before training):
  - Primary: stratified train/validation/test (e.g., 70/15/15 or 80/20) with a fixed seed; the test set is locked and used once for final acceptance.
  - Because the smallest class has 22 examples, a 15% test split yields only a handful per rare class; per-class metrics will be noisy. Use stratified k-fold CV (e.g., 5-fold, repeated) on the non-test data for model selection/stability, and report macro metrics with bootstrap CIs; do not make strong per-class claims for rare classes.
  - Alternative: repeated stratified splits/bootstrapping for stable estimates; final locked holdout for the chosen configuration.
  - No test data in training/hyperparameter tuning; no duplicate/near-duplicate across splits; no source leakage; freeze the split manifest/hash.
- The ADR does not fix the exact split percentages/seeds; the task contract must define them before training and record them. The key requirement is a locked, stratified, deduplicated, leakage-checked split.

### 3.5 Label mapping & taxonomy coverage
- Kaggle `Category` has 24 broad values (e.g., INFORMATION-TECHNOLOGY, BUSINESS-DEVELOPMENT, ADVOCATE, CHEF, FINANCE, ENGINEERING, ACCOUNTANT, FITNESS, AVIATION, SALES, APPAREL, DIGITAL-MEDIA, AGRICULTURE, AUTOMOBILE, BPO, etc.). Twodots subcategories are admin-created and dynamic; the repo has no migration-seeded or production/live catalog — only a small demo seed catalog in `server/apps/accounts/management/commands/seed.py` (3 categories, 4 subcategories, 6 skills) — so the actual live taxonomy/count is unknown at ADR time.
- Required artifact: an explicit mapping table from each Kaggle category to Twodots Category/Subcategory (or “unmapped/other”), with one-to-one, one-to-many, many-to-one, and parent/child decisions. Do not invent mappings. If a CV can belong to multiple subcategories, define single-best vs multi-label behavior; the current contract is single best Subcategory.
- If the target taxonomy is finer/coarser than 24, use a two-stage parent→child approach or a label-set-aware model; a fixed 24-class head cannot represent new/renamed labels. Include descriptions if available/approved (currently not stored) to improve label semantics; otherwise names only.
- Coverage: evaluate on a representative snapshot of active subcategories, including rare/uncommon ones, and test the fallback for unmapped/new labels. Do not claim coverage of the live catalog from the Kaggle 24 categories alone.

### 3.6 Class imbalance & coverage
- Counts: 22–120 per class; common ~116–120, rare BPO 22, AUTOMOBILE 36, AGRICULTURE 63. Macro metrics matter; accuracy can be dominated by common classes. Use stratified splits, class weights/weighting in loss if validated, and report per-class precision/recall/F1 and confusion matrices. Avoid synthetic oversampling that creates unrealistic text; if used, validate it does not improve test performance by memorization. Check coverage by CV section (summary/skills/experience/education), length, format (PDF/DOCX/text), language, and parser success; the Kaggle data may not represent Twodots' real uploads (regional/format/quality differences).
- Rare classes: do not over-interpret per-class deltas; report support counts and CIs. If a class has too few examples for reliable evaluation, say so rather than claiming improvement/degradation.

### 3.7 Retention, access, governance
- Training data and artifacts: store in an access-controlled, encrypted data lake/artifact store; restrict access; log access; no raw text in git/reports/logs; define retention/deletion and retraining/rollback; hash datasets/artifacts; maintain a data card (provenance, license, consent, PII, splits, label mapping, known limitations).
- No production Twodots candidate data in the experiment; no production credentials in the training environment; if production data is ever proposed, a separate data-processing/legal approval and privacy review are required.
- OQ-013 (retention) applies to production records; training-data retention is a separate decision for this experiment. The ADR does not set a retention period; the owner/legal must.
- Data provenance records: source URLs/pages, license/CC0 evidence, consent records, provider statement, collection/processing dates, transformations, and any restrictions. For `resume_data.csv`, require the Neuralframe AI provenance package and confirmation that training use is permitted.

### 3.8 Data-use rule (explicit)
- Allowed for this ADR's offline experiment: only the external `docs/test/` datasets, after provenance/legal/security approval, with dedup/splits/mapping, and with no Twodots production CV data.
- Forbidden: any Twodots `EmployeeCV`/S3 CV/production data; using `matched_score` as ground truth; training a parser on `resume_data.csv` without raw text/annotations; committing raw CV text/model artifacts to git; using `resume.pdf` without explicit consent.
- If any gate fails, stop; do not “use it anyway” because the data is convenient.

## 4. Method (if approved)

### 4.1 What would be trained
- (c) Frozen-encoder head: freeze MiniLM; train a linear/MLP head on the same aggregated embedding used at inference (mean-normalized chunk embedding, or a defined aggregation of chunk embeddings). Keep chunking/aggregation fixed. Output: scores over the mapped label set. This is the cheapest test of whether the frozen representation is sufficient.
- (b) Fine-tuned encoder: continue training MiniLM (full or partial; e.g., freeze lower layers) with a label-set-aware objective. Preferred formulation: bi-encoder/contrastive or multiple-choice over (CV text, label text) pairs, so new/renamed labels can be encoded at inference. A fixed softmax head over 24 labels is simpler but less taxonomy-adaptive; use only for a stable mapped snapshot. Use cross-entropy/contrastive/triplet loss with in-batch and hard negatives; class weighting if validated; early stopping on validation macro-F1/top-1.
- (d) Reranker/validator: cross-encoder scoring (CV text, label) pairs, or a bi-encoder reranker; train on positives and hard negatives; use zero-shot top-k candidates at inference. Cross-encoder adds k forward passes; measure latency/cost. A reranker can improve fine distinctions but may not fix missing/parser-corrupted text.
- (e) Parser: only with raw text + reliable field annotations; sequence-labeling/extractive model or a learned extractor. Evaluate field-level precision/recall/F1 and end-to-end category accuracy; keep deterministic parser as fallback; no auto-apply. Not appropriate now with `resume_data.csv` as-is.
- What is not trained: no generative/LLM rewriting; no auto-apply; no use of protected attributes; no change to payment/entitlement logic.

### 4.2 Input representation, chunking, labels
- Text source: use the same text representation as production (parser output/full extracted text, or a defined combination of summary/skills/experience/education). If using full raw text, note that parser errors are included; if using structured fields, the model cannot recover missing fields. The task contract must fix the text source and normalization.
- Chunking: keep 140 words/25 overlap (or a validated variant) and the 256-subword limit; mean-normalize chunk embeddings. Current production behavior aggregates chunk embeddings by mean-of-all-chunks; Task A found this regresses against the single/256-token baseline (−0.0829 top-1; §5.1). Max-similarity pooling is the authorized pending fix (separate implementation task, not yet implemented). The task contract must record which aggregation is used; do not silently change the inference aggregation and do not assume the pending fix is live. If training a cross-encoder, define how chunks/pairs are fed. Truncation/max length fixed and recorded.
- Labels: label text = category/subcategory name (and description if available/approved). Map Kaggle labels to Twodots labels via the approved mapping. For label-set-aware training, include label text in the input/pair; for a fixed head, use the mapped label index. Unknown/unmapped labels → fallback (zero-shot/manual) at inference; never silently drop an active category.
- Output: single best Subcategory + confidence, preserving the existing contract; if multi-label/parent-child is needed, a separate contract/UX.

### 4.3 Candidate experimental designs (detail)
- (c) Linear head: freeze encoder; extract embeddings for train/val/test using the exact production preprocessing/chunking; train head with class weights if needed; early stopping; multiple seeds. Low cost; fast to iterate. If it matches zero-shot, fine-tuning the encoder may not be worth it.
- (b) Fine-tune encoder: start with the frozen-head result; if the gap remains, fine-tune with a small learning rate, partial freezing, weight decay/dropout, early stopping; compare full vs partial vs LoRA/adapter if feasible. For a 6-layer MiniLM, full fine-tuning is plausible on a single GPU; CPU fine-tuning may be slow/impractical for iteration—measure. Use a label-set-aware objective if dynamic taxonomy is required. Monitor overfitting, calibration, and per-class metrics.
- (d) Reranker: use zero-shot top-k (e.g., k=5–10, contract-set) and train a cross-encoder or bi-encoder to rescore. Hard negatives from confused categories; positives from labels. Evaluate top-1/top-3 and latency; a cross-encoder may be too slow for real-time, but this is a background CV task, so latency tolerance is higher—measure. Keep the zero-shot score as a feature/fallback.
- (e) Parser: separate data/ADR; do not fold into the matcher experiment unless the owner explicitly wants joint optimization. Parser errors should be measured separately.

### 4.4 Hyperparameters (starting points, not prescriptions)
- AdamW; learning rate: head 1e-4 to 3e-4 (tune on validation); full encoder 1e-5 to 3e-5 (or lower with partial freezing); warmup 5–10%; weight decay 0.01; dropout 0.1 (or model default); batch size 8/16/32 with gradient accumulation; 2–5 epochs with early stopping; max length 256 subword tokens; grad clipping 1.0; seeds 42/1337/2026 (or a fixed set) for reproducibility; class weights only if validation supports; no test-set tuning. These are starting points; the task contract must record the actual values and selection procedure. Do not claim these are optimal.
- If using LoRA/PEFT, specify target modules/rank/alpha/dropout and base model revision; merge only for deployment if needed; verify compatibility. The current dependency pins do not include PEFT/trl; adding them is a dependency change requiring approval.

### 4.5 Environment, compute, cost, latency, memory
- Self-hosted, no paid API. Current ML runtime is CPU-only (`requirements.txt`). Fine-tuning may need a GPU or larger CPU/memory; this is an infrastructure/compute decision. Do not assume ECS/Fargate/GPU; the current approved direction is single EC2 + Docker Compose.
- Training: offline/isolated, not in the production request path; measure CPU/GPU time, memory, storage, and cost; obtain budget approval. Inference: MiniLM is small; measure p50/p95 latency, throughput, cold start, model load memory, worker memory, and concurrency on the target EC2 size (docs consider t3.medium 4 GiB tight, t3.large 8 GiB more practical; measure, do not guarantee). A reranker adds k forward passes; a head adds negligible compute; a fine-tuned encoder has similar size but possibly different speed.
- Cost model: training compute (one-off), artifact storage, inference CPU/GPU time, model load/swap, and operational monitoring. No dollar estimates in this ADR (rates/instance sizes not fixed); the task contract must include a measured cost model and owner approval.
- Deployment: controlled worker lifecycle; do not load the model in every web worker (ARCHITECTURE:347–349); isolate ML in the Celery worker; model artifact from a versioned store; startup/health checks; worker recycling; memory headroom; fallback if model load/inference fails; no unbounded memory; monitor CPU credits/burstable performance if T-family.
- Scalability: do not introduce microservices/GPU cluster unless measurements justify; a single worker with batching may suffice. If throughput requires more, that is an infrastructure decision.

### 4.6 Reproducibility, registry, versioning, rollback
- Record: dataset name/version/hash, split manifest/hash, label mapping version, code commit, environment lock (including any new dependencies), hyperparameters, seeds, hardware, metric scripts, model artifact hash, and evaluation output. Fix seeds; run at least multiple seeds for the final comparison; report mean±SD/CIs.
- Model registry: versioned, access-controlled artifact store (e.g., S3/approved registry) with metadata; do not commit models/raw text to git. Include base model revision, fine-tune method/adapters, label mapping, training data hash, metrics, and approval/reference. `ml_model_version` should identify the exact artifact/revision; if the field format changes, that is a separate contract/approval.
- Rollout/rollback: feature flag/model selection setting; default zero-shot; canary/small traffic; compare live/offline metrics where lawful; rollback to previous model/zero-shot; keep previous artifacts; monitor errors/latency/confidence distribution; no auto-apply; employee confirmation remains. If the fine-tuned model is worse or behaves unexpectedly, revert immediately. Data/model rollback: retain training data/artifacts per retention decision; do not delete evidence needed for audit/rollback.
- Drift/retraining: monitor input distribution, parser success, confidence distribution, employee override/correction rates (without CV text), and category mix; define retrain triggers and governance. Do not retrain on Twodots candidate data without separate approval.

### 4.7 Integration, fallback, OQ-028, logging/audit
- Integration: preserve `match_categories(extracted_text, active_categories) -> (best_subcategory, confidence)`; the implementation can swap the model/scoring internally behind the interface. If the interface must change (e.g., multi-label, descriptions, model metadata), that is a separate contract/API/schema change with tests/approval. `tasks.py` must still store `suggested_category`, `ml_suggested_category`, `confidence`, `ml_model_version`; model version must be set for the actual artifact, not just `ML_MODEL_NAME` if the format changes.
- Fallback: if the model is unavailable, fails, times out, or produces an invalid/unmapped label, fall back to zero-shot (if available) or manual selection; never block upload/extraction; keep the CV; do not auto-apply. Define timeouts/retries and worker isolation. A fine-tuned model must not silently replace zero-shot in a way that loses the catalog fallback.
- OQ-028: confidence thresholds, low-confidence UI, manual category selection, and audit metadata remain open. The experiment can measure calibration/confidence distributions and employee override behavior (if ethically/privately permissible), but must not implement a threshold/auto-reject/auto-apply or present confidence as calibrated. The product remains draft-only; employee override within active categories; manual fallback always available. Any UX change is separate.
- Logging/audit: log model ID/version/revision, artifact hash, processing status, latency, error codes, category/subcategory IDs, and fallback reason—not CV text, parsed fields, or embeddings. Do not put CV text in Celery payloads/results, error-tracking, analytics, or monitoring (AGENTS.md §9.3). Audit access to training data/artifacts separately. Ensure logs/errors cannot leak PII; redact/free-text fields. Keep provenance for the suggestion (model version, processing status, confidence metadata where available) per BR-EMP-004.
- Data/privacy: no production Twodots candidate data; no external paid API; no public model hubs; artifact encryption/access; PII-leak tests; bias review.

### 4.8 Performance/cost acceptance envelope (to be measured)
- Define before training: p50/p95 inference latency, throughput (CVs/min or per batch), cold-start/model-load time, peak worker memory, CPU/GPU utilization, error/fallback rate, and cost per 1,000 CVs (or per inference) on the target deployment. Compare zero-shot, head, fine-tuned, and reranker. The ADR does not set numeric SLOs; the owner/ops must approve. The current OQ-006 targets are for search/JSON endpoints, not ML inference; do not conflate them. If ML inference exceeds the approved envelope, keep zero-shot or scale/isolate with approval.

## 5. Evaluation & Acceptance

### 5.1 Baseline status
Task A offline evaluation completed 2026-12-29. Report: `/tmp/opencode/eval_report.md`; metrics: `/tmp/opencode/eval_metrics.json`; scripts: `/tmp/opencode/eval_a/`. No raw CV text or PII is copied here.
- Dataset: `docs/test/Resume/Resume.csv` has 2,484 rows and 24 categories (not 25). Duplicate-group-aware stratified 70/15/15 split, seed 42: train 1,749 / val 373 / test 362; the test split contains no duplicate group.
- Benchmark caveat: the test split is the Kaggle 24-category benchmark, not the Twodots catalog. Label mapping coverage against the repo catalog is 0 single-label defensible mappings (the repo has only a demo seed catalog).
- Confidence is uncalibrated: 100% of predictions are below 0.2 (mean ≈ 0.054); ECE 0.4300 (chunked) / 0.5118 (single). OQ-028 remains open.

| Variant (test split, n=362) | Top-1 | Top-3 | Macro-F1 |
|---|---|---|---|
| Production matcher (mean of all chunks; mean 7.29 chunks/doc) | 0.4807 | 0.6906 | 0.4549 |
| Single/256-token baseline | 0.5635 | 0.7265 | 0.5260 |

- Chunked vs single top-1 delta: −0.0829, paired bootstrap 95% CI [−0.1271, −0.0359].
- Pooling diagnostic (test split): first chunk only top-1 0.5691 / top-3 0.7210; max-similarity pooling top-1 0.5552 / top-3 0.7735; last chunk only top-1 0.3204 / top-3 0.5221.
- Structured-only parser variant: top-1 0.3149; confounded by parser quality on the Kaggle text, so not a clean matcher comparison.
- Task A recommendation: fix chunk aggregation first (first chunk or max-similarity), align labels to the real Twodots catalog, and build a supervised baseline before considering fine-tuning. Do not start fine-tuning now.
- Orchestrator decision: the mean-of-all-chunks aggregation defect will be fixed in production to max-similarity pooling (implementation pending, separate task). This ADR records that decision; the fix is not implemented here.

### 5.2 Splits & leakage (define before training)
- Deduplicate exact/near duplicates; group PDFs/CSV/resume_data appropriately; exclude `resume.pdf` from training/eval; lock a stratified split manifest with a fixed seed and hash. Use train/val/test (e.g., 70/15/15 or 80/20) and/or repeated stratified k-fold on the non-test data; the test set is used once. The smallest class (22) makes per-class test metrics unstable; report support/CIs and avoid strong rare-class claims. Ensure no duplicate/near-duplicate across splits, no source leakage, and no `resume_data.csv`/`Resume.csv` double-counting if both are used. The task contract must freeze the exact split script and manifest before training.

### 5.3 Metrics
- Primary: top-1 accuracy and macro-F1 (or a primary metric chosen by the owner; if none, top-1 and macro-F1 jointly). Secondary: top-3 recall, micro-F1/accuracy, per-class precision/recall/F1, confusion matrix, support counts, calibration (reliability/ECE/Brier) if confidence is used, fallback/low-confidence behavior, and employee override/correction signals if available (privacy-safe aggregates).
- Parser (if in scope): field-level precision/recall/F1 for skills/experience/education, exact/normalized match, end-to-end category accuracy, and parser failure rate; compare to the deterministic parser and, if available, employee-confirmed gold. Do not use exact match alone for free-text/skills.
- Operational: latency p50/p95, throughput, cold start, peak memory, error/fallback rate, cost per inference/1,000 CVs, and model load time.
- Report macro and micro, per-class, and confidence intervals; do not report only accuracy. Include the no-chunking and frozen-head baselines.

### 5.4 Baselines & comparisons
- Baseline: current zero-shot MiniLM with chunking (production behavior), same text source, same active-category snapshot, same split. Ablation: zero-shot without chunking (to isolate the chunking change). Cheap candidate: frozen-embedding head. If approved: fine-tuned encoder (label-set-aware) and/or reranker. Compare on the same test/CV folds; use paired tests/bootstrap for differences. Include the no-fine-tuned control and the fallback path.
- If Task A has already produced a baseline, use it; otherwise the experiment must reproduce it with the frozen harness. Do not compare a candidate to a differently preprocessed/differentiated baseline.

### 5.5 Statistical & practical significance
- Use bootstrap confidence intervals (e.g., 1,000 resamples) and paired tests (e.g., paired bootstrap for macro-F1/top-1, McNemar for top-1) with a fixed seed; report effect sizes and CIs, not just p-values. Repeat with multiple seeds where training is stochastic; report mean±SD/CIs.
- Practical significance: the owner must set a minimum meaningful gap (e.g., top-1/macro-F1) and acceptable regression limits; this ADR deliberately does not invent those numbers. A statistically significant but tiny improvement is not enough. Require the lower confidence bound of the primary improvement to exceed the owner's practical threshold (or an equivalent pre-registered rule), and no material regression in top-3/macro-F1/per-class support. Pre-register the decision rule before looking at test results.
- Rare classes: report support and CIs; do not claim per-class improvement/degradation when support is too small. Use macro metrics and a per-class review, not aggregate-only claims.

### 5.6 Proposed acceptance criteria (owner to confirm numeric gates)
All must pass; numeric thresholds are placeholders `[OWNER TO SET]`, not product confidence thresholds:
1. **Gates:** data provenance/license/consent, privacy/security, bias review, taxonomy mapping, compute/budget, and OQ-025/OQ-028 status are cleared; Task A baseline exists.
2. **Primary improvement:** the candidate improves the pre-registered primary metric (top-1 and/or macro-F1) by a practically meaningful amount with a lower confidence bound above the owner's threshold; the result is stable across seeds/folds.
3. **No material regression:** top-3, macro-F1, and per-class performance (where support is sufficient) do not degrade beyond the owner-set limit; no rare-class regression hidden by aggregates; fallback/unmapped behavior remains correct.
4. **Catalog/no-regression:** evaluate on a representative active-subcategory snapshot; all active categories are handled; new/renamed/unmapped labels use the defined fallback; the single-best output contract (or an approved multi-label/parent-child contract) is preserved; no pricing/auto-apply behavior changes.
5. **Operational:** p50/p95 latency, throughput, cold start, peak memory, error/fallback rate, and cost per inference/1,000 CVs are within the owner/ops-approved envelope; no unacceptable worker memory/CPU credit impact; model load/startup is acceptable.
6. **Product/privacy:** draft-only, employee confirmation, no auto-apply, manual fallback, OQ-028 unchanged; confidence is not presented as calibrated until OQ-028; no CV text in logs/artifacts/analytics; no Twodots candidate data used; PII-leak checks pass; access controls/provenance verified.
7. **Reproducibility:** fixed data/split/mapping/code/env/seeds; rerun reproduces metrics within a pre-set tolerance; model artifact hash matches; evaluation harness is deterministic (or stochastic variance is reported).
8. **Parser (only if in scope):** field-level metrics vs reliable gold/employee-confirmed data meet the owner-set bar, with no regression vs the deterministic parser and a maintained fallback; no auto-apply; manual review preserved.
9. **Decision:** the owner reviews the report and approves/denies production integration. Fine-tuning proceeds only if Task A shows a meaningful gap and the owner approves; otherwise keep zero-shot.

### 5.7 Decision rule
- If Task A shows no material gap, or the gap is explained by parser/taxonomy/data issues, do not fine-tune; fix the underlying issue and keep zero-shot.
- If a cheap head closes the gap, prefer the head/hybrid with fallback over full fine-tuning.
- If a label-set-aware fine-tune/reranker is justified, run it as a separate, gated experiment with the same acceptance criteria; a fixed 24-class head is not sufficient for a dynamic catalog.
- Any production change is a separate decision with canary/rollback and OQ-028 alignment.

## 6. Risks, Mitigations, Open Questions, Approval Gates

### 6.1 Risks
| Risk | Impact | Mitigation | Gate |
|---|---|---|---|
| Provenance/consent/license breach | High | Verify/legal review; no use until cleared; data card | Legal/privacy |
| PII memorization/leakage | High | Minimization/access/artifact controls/PII tests/no public hubs | Security/privacy |
| Label/taxonomy mismatch/fixed labels | High | Mapping, label-set-aware/reranker, fallback, parent-child | Owner/engineering |
| Class imbalance/rare classes | Medium-high | Stratified splits, macro/per-class, CIs, no overclaim | Evaluation owner |
| Leakage/dedup | High | Dedup/group splits/locked test/no PDF+CSV double count | Data/eval |
| Overfitting/label noise | Medium-high | Frozen head first, regularization/early stopping, CV/seeds, label review | Evaluation owner |
| Calibration/OQ-028 | Medium | Measure calibration; no thresholds/auto-reject; employee override; open decision | Owner/OQ-028 |
| Parser error propagation | Medium-high | Fix parser/text; end-to-end eval; fallback; separate parser ADR | Engineering |
| Cost/latency/memory/CPU | Medium | Measure; offline training; instance sizing; isolation; no ECS/GPU assumption | Owner/ops |
| Maintenance/retraining/drift | Medium | Registry/versioning/monitoring/retrain triggers/rollback | Engineering/owner |
| Bias/fairness | Medium-high | Subgroup review, no protected attributes, mitigation, documentation | Bias reviewer |
| Security/supply chain | Medium-high | Isolated env, pinned deps, artifact signing/access, secrets, data poisoning checks | Security |
| Data in repo/untracked | Medium | Access-controlled data lake, no raw text in git, hashes/data card | Owner/security |
| Single EC2/CPU limits | Medium | Measure; separate compute/GPU decision; no production load until gated | Owner/ops |

### 6.2 Open questions
1. **OQ-025 ambiguity (clarified by owner, 2026-12-29; resolved for this ADR):** The owner recorded that: (a) training a model is allowed in principle but requires the owner's explicit approval; (b) external public/consented datasets may be used in principle, subject to that explicit owner approval; (c) Twodots candidate CVs require the owner's explicit approval plus a privacy review. This ADR is not approval, and no training has been approved (see §8).
2. OQ-028: confidence/fallback/override thresholds/UX remain open; the ADR must not set them. Does the owner want calibration measurement? What confidence presentation is allowed?
3. Taxonomy: what is the actual active subcategory set/count? Should descriptions be stored/used? What is the mapping policy for admin additions/renames? Single-best vs multi-label? Parent→child?
4. Data: verify Kaggle CC0/scraped livecareer.com terms and PII; verify Neuralframe AI provenance/consent/training rights; confirm `resume_data.csv` row semantics and `matched_score` meaning; confirm `resume.pdf` ownership/consent; provide data cards/license/consent records.
5. Parser: is parser improvement in scope? If yes, provide raw text + reliable annotations + consent; separate ADR/eval. Otherwise keep deterministic parser.
6. Compute: CPU/GPU/budget/instance/artifact store/training environment; is a single GPU acceptable? What is the cost ceiling?
7. Evaluation: primary metric, practical significance threshold, per-class minimum support, calibration acceptance, latency/cost SLOs; who labels/validates and who signs off.
8. Bias/fairness: scope, reviewer, lawful subgroup analysis, mitigation owner.
9. Model registry/rollback: owner/store/retention; whether `ml_model_version` format/schema changes are needed (separate approval).
10. Employee-confirmed data: may it be used for future training? Requires separate approval, privacy/terms review, and consent; do not assume.

### 6.3 Approval gates (no gate = no training)
- Owner: approve this ADR's conditional direction, the bounded offline experiment (if any), data use, compute/budget, acceptance thresholds, and any production integration separately.
- Legal/privacy/data provenance: verify licenses/consent/CC0 vs scraped terms; PII/retention/cross-border; provider confirmation; `resume.pdf` consent.
- Security: training environment, data/artifact access, PII-leak tests, model extraction, supply chain, logging.
- Engineering/architecture: integration contract, tests, migration/schema changes (if any), rollout/rollback, observability.
- OQ-025/OQ-028 updates: model class/versioning and confidence/override behavior.
- Data provider/Neuralframe: provenance/license/training-rights confirmation (if using that dataset).
- No production deployment, auto-apply, confidence threshold, or existing-doc change without separate approval.

### 6.4 Stop/rollback conditions
Stop if: provenance/legal/security gate fails; data leakage/duplication cannot be resolved; the gap is not robust; cost/latency/memory exceeds the envelope; the model cannot handle the dynamic catalog; OQ-028 requires a behavior the experiment cannot support; or the owner declines. Roll back to the previous model/zero-shot immediately if production behavior degrades; keep artifacts/audit evidence; do not delete training data needed for investigation.

## 7. Implementation Task Contract (proposed, not executed)

### 7.1 Task identity & classification
- **Proposed task ID:** ML-FINETUNE-001 (offline experiment) / ML-FINETUNE-001-DEPLOY (separate, later).
- **Classification:** consequential for any production use; the offline experiment is approval-gated and bounded. Not authorized by this ADR.
- **Owner:** orchestrator assigns a dedicated ML/backend specialist and a data/provenance reviewer; one writer per file; no overlapping write sets.

### 7.2 Objective / non-goals
- **Objective:** determine, with reproducible evidence, whether a fine-tuned or reranked matcher improves the real Twodots category task enough to justify a gated production path; if yes, produce a tested, versioned, rollback-ready candidate behind the existing interface. If no, document the decision to keep zero-shot.
- **Non-goals:** no production deployment; no auto-apply; no confidence thresholds/OQ-028 behavior; no Twodots candidate CV training; no parser training on `resume_data.csv`; no changes to existing docs/tests/migrations/settings; no commits/pushes/deploys.

### 7.3 Allowed files / forbidden scope (proposed)
- **Allowed (new, offline only):** a training/eval harness under `server/ml_experiments/` or `server/apps/employees/ml/experiments/`; data card/mapping/eval reports under `docs/ml/`; config/lockfiles only if approved; model artifacts in external versioned storage, not git. Production code only if a separate contract explicitly approves it.
- **Forbidden:** `server/apps/employees/ml/matcher.py`, `parsers.py`, `tasks.py`, models/migrations/settings/tests/existing docs; production deployment; auto-apply; confidence thresholds; training on Twodots candidate data; using `matched_score` as ground truth; committing raw CV text/model artifacts.

### 7.4 Dependencies & frozen contracts
- Dependencies: Task A report; data provenance/license/consent/legal/security signoff; taxonomy snapshot and approved mapping; compute/budget; evaluation/statistics plan; OQ-025/OQ-028 status; data provider confirmation if using `resume_data.csv`.
- Frozen contracts: `match_categories(extracted_text, active_categories) -> (best_subcategory, confidence)`; draft-only/employee confirmation/no auto-apply; `EmployeeCV` metadata fields; active/inactive catalog semantics; OQ-028 open. Any interface/schema change requires a separate contract/approval.

### 7.5 Steps
1. Data validation/provenance/license/consent; PII scan; dedup/near-duplicate report; extract coverage (including the one 0-char PDF).
2. Label mapping/taxonomy snapshot; single-best vs multi-label/parent-child decision; unmapped/other policy.
3. Lock stratified split manifest + leakage checks (no duplicate/near-duplicate across splits; no PDF/CSV double count; exclude `resume.pdf`).
4. Baseline evaluation: current zero-shot with chunking; no-chunking ablation; same text/taxonomy/split; metrics/CIs.
5. Frozen-embedding head experiment; multiple seeds; compare.
6. If warranted, label-set-aware fine-tune/reranker experiment; model selection on validation only; final test once.
7. Operational measurement: latency/memory/cold start/throughput/error/fallback/cost on target deployment; no production load.
8. Privacy/security/bias checks; log/artifact audit; reproducibility rerun; artifact hash.
9. Report + owner decision; only if approved, separate integration/canary/rollback contract.

### 7.6 Verification commands/criteria (proposed; exact commands frozen later)
- Dataset validation: schema/counts/empty/encoding/list-field checks; exit 0; report duplicate/near-duplicate and 0-char PDFs.
- Split/leakage: duplicate/near-duplicate across splits = 0; split manifest hash recorded; test set untouched until final.
- Baseline/candidate evaluation: produce metrics with CIs/per-class/support; paired tests/seed variance; no missing required rows.
- Reproducibility: rerun with fixed seeds/env/data yields metrics within the pre-set tolerance; artifact hash matches.
- Privacy/security: no CV text/parsed fields/embeddings in logs/artifacts/reports; PII-leak checks pass; access controls verified.
- Regression: existing backend test suite (`pytest`) remains green; no production code changed unless separately approved; lint/typecheck for any new harness code.
- Operational: measured latency/memory/cost within the owner-approved envelope; fallback tested (model unavailable/invalid/unmapped label).
- Acceptance: all items in §5.6 pass or the owner explicitly records a documented exception.

### 7.7 Report format
- Data card: provenance, license/consent claim, PII, transformations, known limitations, hashes.
- Splits/leakage: manifest, counts, class distribution, dedup/near-duplicate results, PDF coverage (2,484/2,484; one 0-char PDF).
- Metrics: baseline vs candidates, top-1/top-3, macro/micro-F1, per-class/support, confusion/calibration, CIs/seed variance, parser metrics if applicable.
- Operational: latency p50/p95, throughput, cold start, peak memory, error/fallback, cost per 1,000 CVs.
- Risk/decision: what worked/failed, gaps, artifact hash, recommendation (proceed/keep zero-shot/defer), owner approvals needed, limitations.

### 7.8 Exclusions
No candidate Twodots CV data; no production deployment; no auto-apply; no OQ-028 confidence thresholds; no parser training on `resume_data.csv`; no changes to existing docs/tests/migrations/settings/production code unless separately approved; no commits/pushes/deploys.

### 7.9 Ownership/parallelism
- One writer for the harness/report; separate writer for data card/mapping if needed; no overlapping writes. Data validation/provenance and baseline evaluation can run in parallel after the contract is frozen; training experiments are sequential after baseline; integration/rollout only after owner approval and a separate contract.

## 8. Decision Requested
Recorded owner clarification (2026-12-29, OQ-025; §6.2 item 1): training a model is allowed in principle but requires the owner's explicit approval; external public/consented datasets may be used in principle subject to that explicit owner approval; Twodots candidate CVs require the owner's explicit approval plus a privacy review. This ADR is not approval, and no training has been approved.

Task A status: baseline is complete (§5.1). Task A recommends fixing chunk aggregation first (first chunk or max-similarity), aligning labels to the real Twodots catalog, and building a supervised baseline before any fine-tuning decision. The orchestrator authorized the max-similarity pooling fix as a pending implementation task; no fine-tuning is authorized.

The owner is asked to choose one:
- **A. Recommended:** approve the conditional no-train path — keep zero-shot, complete Task A and data/provenance/legal/security gates, and revisit only if a material gap is demonstrated.
- **B.** Approve a bounded offline experiment (no production) after gates, starting with a frozen-embedding head and escalating to a label-set-aware fine-tune/reranker only if justified.
- **C.** Reject/defer fine-tuning; keep zero-shot and focus on parser/UX/catalog.

This ADR is not approval. Nothing is approved until the owner explicitly approves it. No training, integration, deployment, auto-apply, or confidence-threshold change until the relevant gates and owner approvals are recorded.
