"""Audit helpers (model will be added in audit app; this provides safe no-op/log hook)."""

import logging

logger = logging.getLogger("twodots.audit")


def record_audit(*, actor, action: str, target_type: str = "", target_id=None, metadata=None):
    """Record an audit event.

    Phase 0 provides a structured logger hook; the AuditLog model
    lands in Phase 7/earlier as needed.
    Callers must not log secrets or full CV contents.
    """
    logger.info(
        "audit action=%s actor=%s target_type=%s target_id=%s metadata_keys=%s",
        action,
        getattr(actor, "id", None),
        target_type,
        target_id,
        sorted((metadata or {}).keys()),
    )
