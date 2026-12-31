"""Authorization for the admin dashboard API.

Deny by default. The summary is staff/superadmin only; no employer, employee,
or subadmin access path is granted. If a granular permission is approved later,
add it here as an additional required permission rather than relaxing this
class.
"""

from rest_framework.permissions import BasePermission


class IsAdminOperator(BasePermission):
    """Allow authenticated active Subadmins and Superadmins only."""

    message = "Admin commerce access requires a Subadmin or Superadmin account."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in ("subadmin", "superadmin")
        )


class IsStaffAdmin(BasePermission):
    """Allow superadmins and Django staff; everyone else is denied."""

    message = "Admin summary access requires staff or superadmin privileges."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superadmin or user.is_staff)
        )
