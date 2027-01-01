import logging
import os

from celery import Celery
from celery.signals import task_failure, task_postrun, task_prerun

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings.dev")

app = Celery("server")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Results live in the Redis result DB (DB 1 in deployment), separate from the
# broker (DB 0) and the Django cache (DB 0). Explicit 1-day expiry (Celery's
# default) keeps result keys from accumulating.
app.conf.result_expires = 24 * 60 * 60

# Delivery semantics: Celery's default early ack is intentional for
# send_notification_email (an SMTP send is not idempotent; redelivery would
# duplicate mail). Per-task max_retries are set where retry is useful
# (extract_cv: 2, email/cleanup: 3). Do not enable CELERY_TASK_ACKS_LATE
# globally without making every task idempotent; if at-least-once delivery is
# required for the ML/cleanup tasks, add per-task acks_late annotations after
# an idempotency review.

# Beat schedule for the Phase 0 placeholder tasks. Task names must match the
# modules that register them (apps.core.tasks.*).
app.conf.beat_schedule = {
    "core-cleanup-expired-uploads": {
        "task": "apps.core.tasks.cleanup_expired_uploads",
        "schedule": 24 * 60 * 60,  # daily
    },
    "core-health-check-task": {
        "task": "apps.core.tasks.health_check_task",
        "schedule": 60 * 60,  # hourly
    },
    "accounts-process-scheduled-deletions": {
        "task": "apps.accounts.tasks.process_scheduled_deletions",
        "schedule": 24 * 60 * 60,  # daily
    },
}

logger = logging.getLogger("twodots.celery")


@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, **kwargs):
    logger.info("Task started: %s[%s]", getattr(task, "name", sender), task_id)


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, state=None, **kwargs):
    logger.info(
        "Task finished: %s[%s] state=%s", getattr(task, "name", sender), task_id, state
    )


@task_failure.connect
def task_failure_handler(
    sender=None, task_id=None, exception=None, einfo=None, **kwargs
):
    logger.error(
        "Task failed: %s[%s] - %s",
        getattr(sender, "name", "unknown"),
        task_id,
        exception,
        exc_info=einfo,
    )
