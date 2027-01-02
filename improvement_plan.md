# Twodots — Improvement Plan: 1-Day Implementation Sprint

**Date:** 2026-12-30
**Scope:** High-priority improvements identified from architecture deep dive
**Status:** Planning document — not yet implemented (all items planned but NOT implemented)
**Constraint:** All changes must be backend-only (frontend is code-complete but gated). No commits, pushes, or deployments. No migration application without explicit authorization.

**Current verified state:**
- Backend test suite: 467 tests passing, 0 failed
- Django system check: PASS
- `makemigrations --check --dry-run`: PASS
- `ruff check`: PASS
- All working-tree changes uncommitted
- 12 Django apps fully implemented; ~60+ API endpoints
- Frontend: code-complete (118 source files, React 19 + TypeScript + Vite) but gated pending design approval

---

## Sprint Objectives (Priority Order)

All items below are **planned but NOT implemented**. They are candidates for future sprint work.

1. **Rate limiting & throttling** on auth, OTP, and payment endpoints (security-critical) — planned, not implemented
2. **OpenAPI/Swagger documentation** via drf-spectacular (API contract for Phase 9 frontend) — planned, not implemented
3. **Structured logging + correlation IDs** (production observability) — planned, not implemented
4. **SSE endpoints** for CV extraction progress and payment confirmation (UX improvement) — planned, not implemented
5. **pgBouncer** in Docker Compose (connection stability) — planned, not implemented
6. **Response caching** for catalog/pricing (read performance) — planned, not implemented
7. **Audit log hash chaining** (forensic integrity) — planned, not implemented

**Note:** No items in this plan have been implemented. All verification commands at the end of this document are to be run against the current (unimplemented) state; none of the described changes exist in code yet.

---

## 1. Rate Limiting & Throttling

### Problem
Auth endpoints (login, register, OTP verify, password reset) and payment endpoints have no endpoint-level rate limiting. OTP has 5-attempt lockout per record, but no IP-based or global throttling. Credential stuffing and OTP brute-force are possible.

### Dependencies to Add
```
# server/requirements.txt
django-ratelimit==4.1.0
```
DRF built-in throttling (DEFAULT_THROTTLE_CLASSES) is already available. django-ratelimit is for decorator-based per-view control.

### Files to Modify

#### A. server/server/settings/base.py
Add to REST_FRAMEWORK dict:
```python
REST_FRAMEWORK = {
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/min",
        "user": "120/min",
        "otp_verify": "10/min",
        "otp_request": "5/min",
        "login": "10/min",
        "register": "5/min",
        "password_reset": "5/min",
        "checkout": "20/min",
        "payment_verify": "20/min",
    },
}
```

#### B. server/apps/accounts/views.py
Apply throttle scopes to specific views using ScopedRateThrottle.

#### C. server/apps/payments/views.py
Apply throttle scopes to RazorpayVerifyView and OrderCheckoutView.

#### D. OTP request throttling
Add IP-based throttling using django-ratelimit decorator on registration views.

### Tests to Add
- server/tests/test_rate_limiting.py (new file)

### Acceptance Criteria
- All auth endpoints return 429 with Retry-After header when exceeded
- Throttle state stored in Redis
- No false positives in test suite

### Note on Test Settings
In server/server/settings/test.py, override throttle rates to high values to avoid test failures.

---

## 2. OpenAPI/Swagger Documentation (drf-spectacular)

### Problem
No machine-readable API contract. Frontend (Phase 9) will need stable, documented endpoints.

### Dependencies to Add
```
drf-spectacular==0.27.2
```

### Files to Modify
- server/server/settings/base.py: Add drf_spectacular to INSTALLED_APPS, DEFAULT_SCHEMA_CLASS, SPECTACULAR_SETTINGS
- server/apps/core/api_urls.py: Add schema/, docs/, redoc/ routes
- Add @extend_schema decorators to key views

### Tests to Add
- server/tests/test_openapi.py (new file)

### Acceptance Criteria
- /api/v1/schema/ returns valid OpenAPI 3.0 JSON
- /api/v1/docs/ renders Swagger UI
- All endpoints appear in schema with correct tags

---

## 3. Structured Logging + Correlation IDs

### Problem
No request correlation. Debugging production payment/webhook issues requires tracing across Gunicorn to Celery to DB.

### Dependencies to Add
```
structlog==24.4.0
python-json-logger==2.0.7
```

### Files to Create/Modify
- server/apps/core/middleware.py: CorrelationIdMiddleware
- server/apps/core/context.py: contextvar for correlation ID
- server/apps/core/logging.py: Redaction filter + logging config
- server/server/settings/base.py: LOGGING config, middleware registration
- server/server/celery.py: Correlation ID propagation to Celery tasks

### Tests to Add
- server/tests/test_logging.py (new file)

### Acceptance Criteria
- Every HTTP response includes X-Correlation-ID
- Logs are JSON-formatted in production
- Correlation ID propagates to Celery task logs
- No secrets/PII in log output

---

## 4. SSE Endpoints (CV Extraction + Payment Confirmation)

### Problem
CV extraction progress and payment confirmation require client-side polling. SSE provides real-time push without WebSocket infrastructure.

### Files to Create/Modify
- server/apps/employees/sse.py: cv_extraction_stream function
- server/apps/employees/views.py: CVExtractionStreamView
- server/apps/employees/api_urls.py: SSE route
- server/apps/payments/sse.py: payment_confirmation_stream function
- server/apps/payments/views.py: PaymentConfirmationStreamView
- server/apps/payments/api_urls.py: SSE route
- Caddyfile: Disable buffering for SSE

### Tests to Add
- server/tests/test_sse.py (new file)

### Acceptance Criteria
- SSE endpoints stream status updates in real-time
- Stream terminates when terminal state reached
- No buffering by reverse proxy
- Ownership enforced (404 for non-owned resources)
- Stream has 5-minute timeout

---

## 5. pgBouncer in Docker Compose

### Problem
Gunicorn + Celery workers each open PostgreSQL connections. Under load, PostgreSQL max_connections will be exhausted.

### Files to Modify
- docker-compose.yml: Add pgBouncer service
- server/server/settings/base.py: Update DATABASE_URL to point to pgBouncer
- server/server/settings/test.py: Keep direct PG (no pgBouncer needed in tests)

### Acceptance Criteria
- docker compose up starts pgBouncer successfully
- Django connects through pgBouncer
- No connection errors under concurrent test load

---

## 6. Response Caching for Catalog/Pricing

### Problem
Catalog and pricing endpoints are read-heavy and rarely change. Every request hits PostgreSQL.

### Files to Modify
- server/server/settings/base.py: Add CACHES config (Redis backend)
- server/apps/catalog/views.py: Cache decorators + invalidation
- server/apps/pricing/views.py: Cache decorators + invalidation

### Tests to Add
- server/tests/test_caching.py (new file)

### Acceptance Criteria
- Catalog list endpoints serve from cache on repeated requests
- Cache invalidated on any write operation
- No stale data served after updates
- Query count reduced by 50% or more on repeated reads

---

## 7. Audit Log Hash Chaining

### Problem
Audit logs are append-only but not tamper-detectable.

### Files to Modify
- server/apps/audit/models.py: Add previous_hash and record_hash fields
- server/apps/core/audit.py: Hash chain computation in record_audit()
- server/apps/audit/management/commands/verify_audit_integrity.py: New command
- Migration: audit/XXXX_add_hash_chain_fields.py (created, not applied)

### Tests to Add
- server/tests/test_audit_integrity.py (new file)

### Acceptance Criteria
- Every new audit record has previous_hash and record_hash populated
- Hash chain is unbroken on sequential creation
- verify_audit_integrity command detects tampering
- Migration is created (not applied)

---

## Sprint Execution Order

Hour 1-2:  Rate limiting (settings + view decorators + tests)
Hour 2-3:  OpenAPI (drf-spectacular install + settings + URL routes + tests)
Hour 3-4:  Structured logging (middleware + contextvar + redaction + Celery propagation + tests)
Hour 4-5:  SSE endpoints (CV extraction + payment confirmation + tests)
Hour 5-6:  pgBouncer (docker-compose + settings + verify)
Hour 6-7:  Response caching (catalog + pricing + invalidation + tests)
Hour 7-8:  Audit hash chaining (model + service + command + migration + tests)

## Files Summary

### New Files
| File | Purpose |
|---|---|
| server/tests/test_rate_limiting.py | Rate limit tests |
| server/tests/test_openapi.py | OpenAPI schema tests |
| server/tests/test_logging.py | Logging/correlation tests |
| server/tests/test_sse.py | SSE endpoint tests |
| server/tests/test_caching.py | Cache invalidation tests |
| server/tests/test_audit_integrity.py | Hash chain tests |
| server/apps/core/middleware.py | Correlation ID middleware |
| server/apps/core/context.py | Contextvar for correlation ID |
| server/apps/core/logging.py | Redaction filter + logging config |
| server/apps/employees/sse.py | CV extraction SSE stream |
| server/apps/payments/sse.py | Payment confirmation SSE stream |
| server/apps/audit/management/commands/verify_audit_integrity.py | Integrity verification command |

### Modified Files
| File | Changes |
|---|---|
| server/requirements.txt | Add drf-spectacular, structlog, python-json-logger, django-ratelimit |
| server/server/settings/base.py | Throttle config, SPECTACULAR_SETTINGS, LOGGING, CACHES, middleware |
| server/server/settings/test.py | Override throttle rates for tests |
| server/server/celery.py | Correlation ID propagation |
| server/apps/core/api_urls.py | Add schema/docs/redoc routes |
| server/apps/accounts/views.py | Throttle scopes on auth views |
| server/apps/payments/views.py | Throttle scopes on payment views |
| server/apps/employees/views.py | CVExtractionStreamView, OrderCheckoutView throttle |
| server/apps/employees/api_urls.py | SSE route |
| server/apps/payments/api_urls.py | SSE route |
| server/apps/catalog/views.py | Cache decorators + invalidation |
| server/apps/pricing/views.py | Cache decorators + invalidation |
| server/apps/audit/models.py | Add hash fields |
| server/apps/core/audit.py | Hash chain computation |
| docker-compose.yml | Add pgBouncer service |
| Caddyfile | SSE buffering disable |

### Migrations (created, not applied)
| Migration | Purpose |
|---|---|
| audit/XXXX_add_hash_chain_fields.py | Add previous_hash, record_hash to AuditLog |

### Verification Commands (run at end of sprint)
```bash
cd server
python -m pytest                          # Full suite
python manage.py check --settings=server.settings.test
python manage.py makemigrations --check --dry-run
ruff check .                              # Lint
```

---

## Risk Notes

1. **Implementation state:** All items in this plan are planned but NOT implemented. No code changes exist yet for any objective. Tests, lint, and system checks below reflect the current verified state (467 tests passing), not the planned changes.
2. Rate limiting in tests: Test settings must override throttle rates to avoid false failures.
3. SSE + reverse proxy: Caddy must not buffer SSE. Test with curl -N against the SSE endpoint.
4. pgBouncer transaction mode: Verify no code uses session-level PostgreSQL features.
5. Cache invalidation: Must invalidate on ALL write paths (create, update, delete). Missing one = stale data bug.
6. Audit hash migration: Existing audit records will have empty hashes. Handle previous_hash="" for first record.
7. Correlation ID in Celery: Verify contextvar propagates correctly through apply_async and delay.
8. **Backend-only constraint:** All changes must be backend-only. The frontend is code-complete but gated pending design approval; no frontend changes are part of this plan.

---

## Post-Sprint Checklist

- [ ] All new tests pass
- [ ] Full backend suite still passes (467 tests)
- [ ] makemigrations --check --dry-run clean
- [ ] ruff check clean
- [ ] python manage.py check clean
- [ ] SSE endpoints tested with curl -N
- [ ] pgBouncer verified under concurrent load
- [ ] OpenAPI schema validates
- [ ] No secrets in logs (manual verification)
- [ ] Documentation updated (this file + ENGINEERING_CONTEXT.md)
