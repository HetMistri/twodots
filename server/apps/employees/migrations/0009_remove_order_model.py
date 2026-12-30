# Removes the Order model from the employees app state only.
#
# The Order model has been relocated to the payments app, which owns the
# ``employees_order`` database table via db_table. This migration removes Order
# from the employees migration state (state_operations) without touching the
# underlying database table, so existing rows and FK references are unaffected.
# The removal is expressed through SeparateDatabaseAndState so that no DDL is
# issued: the table is owned by payments.Order and must not be dropped.
# No data migration is required.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("employees", "0008_employeeprofile_ep_visibility_job_status_and_more"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.DeleteModel(name="Order"),
            ],
        ),
    ]
