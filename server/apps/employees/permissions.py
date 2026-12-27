"""Permissions for employee endpoints."""

from apps.core.permissions import IsEmployee


class IsEmployeeOwner(IsEmployee):
    def has_object_permission(self, request, view, obj):
        profile = getattr(request.user, "employee_profile", None)
        if profile is None:
            return False
        owner_profile = getattr(obj, "employee", None) or obj
        return owner_profile == profile
