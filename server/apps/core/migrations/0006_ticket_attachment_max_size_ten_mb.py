# OQ-014: the ticket-attachment upload limit must be 10 MB (matching CV).

# Migration 0002 seeded the pk=1 singleton with
# ``ticket_attachment_max_size_bytes = 5 MB``. Migration 0004 did not exist for
# this field and the default in the model was still 5 MB until this revision,
# so every migrated database still enforced 5 MB at runtime
# (``PlatformSetting.objects.filter(pk=1)`` in the ticket upload path). This
# revision changes the model default and corrects the legacy seeded row to the
# approved 10 MB without rewriting 0002/0004/0005. The update is scoped to the
# legacy 5 MB value so an administrator-configured limit is never overwritten.

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models

TEN_MB = 10 * 1024 * 1024
LEGACY_FIVE_MB = 5 * 1024 * 1024
ONE_MB = 1024 * 1024
TWENTY_MB = 20 * 1024 * 1024


def update_ticket_5_to_10(apps, schema_editor):
    PlatformSetting = apps.get_model("core", "PlatformSetting")
    PlatformSetting.objects.filter(
        pk=1, ticket_attachment_max_size_bytes=LEGACY_FIVE_MB
    ).update(ticket_attachment_max_size_bytes=TEN_MB)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0005_platformsetting_cv_max_size_ten_mb_data"),
    ]

    operations = [
        migrations.AlterField(
            model_name="platformsetting",
            name="ticket_attachment_max_size_bytes",
            field=models.PositiveBigIntegerField(
                default=TEN_MB,
                validators=[MinValueValidator(ONE_MB), MaxValueValidator(TWENTY_MB)],
                help_text="Maximum ticket attachment size in bytes (1-20 MB).",
            ),
        ),
        migrations.RunPython(update_ticket_5_to_10, migrations.RunPython.noop),
    ]
