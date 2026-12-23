"""Audit helpers. Persists to apps.audit.AuditLog when that app exists."""

import logging
from typing import Any, Optional

logger = logging.getLogger("twodots.audit")


def record_audit(
    *,
    actor=None,
    action: str,
    target_type: str = "",
    target_id: Optional[Any] = None,
    metadata=None,
    ip_hash: str = "",
    user_agent: str = "",
):
    """Record an audit event to the structured log and (when available) AuditLog.

    Callers must not log secrets or full CV contents.
    """
    meta = dict(metadata or {})
    logger.info(
        "audit action=%s actor=%s target_type=%s target_id=%s metadata_keys=%s",
        action,
        getattr(actor, "id", None),
        target_type,
        target_id,
        sorted(meta.keys()),
    )

    try:
        from apps.audit.models import AuditLog

        AuditLog.objects.create(
            actor=actor,
            action_code=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else "",
            metadata=meta,
            ip_hash=ip_hash or "",
            user_agent=user_agent or "",
        )
    except Exception:  # pragma: no cover - audit must never break the flow
        logger.warning("audit persistence failed for action=%s", action, exc_info=True)
