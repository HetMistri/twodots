from celery import shared_task

from apps.accounts.services import execute_due_deletions


@shared_task
def process_scheduled_deletions():
    """Hard-delete accounts whose 31-day deletion grace period has elapsed."""
    return execute_due_deletions()
