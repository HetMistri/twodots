"""Settings package.

Always select an explicit module via ``DJANGO_SETTINGS_MODULE``:

- ``server.settings.dev``  — local development (manage.py, tests)
- ``server.settings.prod`` — containers / deployments
- ``server.settings.test`` — automated tests

There is intentionally no implicit default. Importing the bare package would
otherwise silently fall back to development settings (``DEBUG=True``) in a
deployed container, so it fails loudly instead.
"""

import os

from django.core.exceptions import ImproperlyConfigured

if os.environ.get("DJANGO_SETTINGS_MODULE") in {"server.settings", "settings"}:
    raise ImproperlyConfigured(
        "DJANGO_SETTINGS_MODULE must name a concrete settings module: "
        "server.settings.dev, server.settings.prod, or server.settings.test."
    )
