# Corrective data migration for OQ-014: the CV upload limit must be 10 MB.

# Migration 0002 seeded the pk=1 singleton with ``cv_max_size_bytes = 5 MB``.
# Migration 0004 changed the model default to 10 MB but did not update the
# existing row, so every migrated database still enforced 5 MB at runtime
# (``PlatformSetting.objects.filter(pk=1)`` in the upload/settings paths).
# This migration corrects that legacy seeded row to the approved 10 MB without
# rewriting 0002. The update is scoped to the legacy 5 MB value so an
# administrator-configured limit is never overwritten by a deployment.

from django.db import migrations

TEN_MB = 10 * 1024 * 1024
LEGACY_FIVE_MB = 5 * 1024 * 1024


def set_cv_max_size_to_ten_mb(apps, schema_editor):
    PlatformSetting = apps.get_model("core", "PlatformSetting")
    PlatformSetting.objects.filter(pk=1, cv_max_size_bytes=LEGACY_FIVE_MB).update(
        cv_max_size_bytes=TEN_MB
    )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_platformsetting_cv_max_size_ten_mb"),
    ]

    operations = [
        migrations.RunPython(set_cv_max_size_to_ten_mb, migrations.RunPython.noop),
    ]
