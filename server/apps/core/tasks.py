import logging

from celery import shared_task

logger = logging.getLogger("twodots.tasks")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_expired_uploads(self):
    """Placeholder cleanup task (Phase 3 will implement real logic)."""
    logger.info("cleanup_expired_uploads: no-op (no upload models yet)")
    return "ok"


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def send_notification_email(self, subject, message, recipient_list, from_email=None):
    from django.conf import settings
    from django.core.mail import send_mail

    send_mail(
        subject=subject,
        message=message,
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        recipient_list=recipient_list,
        fail_silently=False,
    )
    logger.info("Email sent to %s: %s", recipient_list, subject)
    return f"sent:{len(recipient_list)}"


@shared_task(bind=True)
def health_check_task(self):
    logger.debug("Health check task executed")
    return "healthy"
