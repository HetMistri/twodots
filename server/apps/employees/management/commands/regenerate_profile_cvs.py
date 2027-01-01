"""Regenerate generated profile CVs for all confirmed profiles."""

from django.core.management.base import BaseCommand

from apps.employees.models import EmployeeProfile
from apps.employees.services import request_profile_cv_regeneration


class Command(BaseCommand):
    help = (
        "Bump profile_version and queue generated CV regeneration for every "
        "confirmed employee profile."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report how many confirmed profiles would be regenerated.",
        )

    def handle(self, *args, **options):
        dry_run = bool(options.get("dry_run"))
        confirmed = EmployeeProfile.objects.filter(confirmed_at__isnull=False)
        if dry_run:
            count = confirmed.count()
            self.stdout.write(str(count))
            return

        count = 0
        for profile_id in confirmed.values_list("id", flat=True).iterator():
            version = request_profile_cv_regeneration(
                profile_id, reason="bulk_regenerate"
            )
            if version is not None:
                count += 1
        self.stdout.write(str(count))
