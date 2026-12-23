"""Middleware for session idle timeout (OQ-031: 24h idle)."""

import time

from django.contrib import auth

IDLE_TIMEOUT_SECONDS = 24 * 60 * 60


class IdleTimeoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.session.get("_auth_user_id"):
            last = request.session.get("last_activity")
            now = time.time()
            if last is not None and (now - float(last)) > IDLE_TIMEOUT_SECONDS:
                auth.logout(request)
                request.session.flush()
            else:
                request.session["last_activity"] = now
        response = self.get_response(request)
        return response
