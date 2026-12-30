# Relocate the Order model from the employees app to the payments app.
#
# The database table ``employees_order`` already exists (created by the
# employees app migrations) and is unchanged, so this migration adds the
# Order model to the payments app state without touching the database.
# No data migration is required because db_table stays stable.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("employees", "0008_employeeprofile_ep_visibility_job_status_and_more"),
        ("payments", "0005_refundrecord_order_protect"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Order",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        (
                            "idempotency_key",
                            models.CharField(max_length=255),
                        ),
                        (
                            "cart_contents_hash",
                            models.CharField(max_length=64),
                        ),
                        ("total_paise", models.PositiveBigIntegerField()),
                        (
                            "currency",
                            models.CharField(default="INR", max_length=3),
                        ),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("pending_payment", "Pending Payment"),
                                    ("paid", "Paid"),
                                    ("failed", "Failed"),
                                    ("cancelled", "Cancelled"),
                                    ("refunded", "Refunded"),
                                ],
                                default="pending_payment",
                                max_length=20,
                            ),
                        ),
                        (
                            "razorpay_order_id",
                            models.CharField(blank=True, max_length=100, null=True),
                        ),
                        (
                            "razorpay_payment_id",
                            models.CharField(blank=True, max_length=100, null=True),
                        ),
                        (
                            "employer",
                            models.ForeignKey(
                                limit_choices_to={"role": "employer"},
                                on_delete=django.db.models.deletion.PROTECT,
                                related_name="orders",
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        "db_table": "employees_order",
                        "indexes": [
                            models.Index(
                                fields=["employer", "-created_at"],
                                name="employees_order_employer_idx",
                            )
                        ],
                        "constraints": [
                            models.UniqueConstraint(
                                fields=["employer", "idempotency_key"],
                                name="uniq_employer_idempotency_key",
                            )
                        ],
                    },
                ),
            ],
        ),
    ]
