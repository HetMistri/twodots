"""Permission helpers and central permission catalogue.

Deny by default. The catalogue below mirrors docs/ARCHITECTURE.md §7.2.
Codenames whose owning app is not yet built are reserved for a later phase
and are not assignable until the corresponding model declares them.
"""

from rest_framework.permissions import BasePermission

# codename -> (owning app, description)
PERMISSION_CATALOGUE = {
    "view_employers": ("employers", "View employer records"),
    "manage_employers": ("employers", "Edit/deactivate employer accounts"),
    "view_employees": ("employees", "View employee records"),
    "manage_employees": ("employees", "Edit/deactivate employee accounts"),
    "manage_categories": ("catalog", "Manage categories, subcategories, skills"),
    "manage_profile_prices": ("pricing", "Create/update profile prices"),
    "view_orders": ("payments", "View orders/order items"),
    "view_payments": ("payments", "View payment/webhook records"),
    "view_purchases": ("discovery", "View purchase entitlements"),
    "manage_refunds": ("payments", "Record approved refund corrections"),
    "manage_platform_settings": (
        "core",
        "File limits, support email, general settings",
    ),
    "view_downloads": ("discovery", "View download history"),
    "manage_permission_groups": ("accounts", "Create/edit permission groups"),
    "manage_subadmins": ("accounts", "Create/edit Subadmin accounts and assignments"),
    "manage_users": ("accounts", "Ban/reactivate/delete user accounts"),
    "view_users": ("accounts", "View user records and profiles"),
    "export_user_data": ("accounts", "Export user profile data as CSV"),
    "request_user_deletion": ("accounts", "Request user account deletion"),
    "view_audit_logs": ("audit", "View audit history"),
    "view_tickets": ("tickets", "View all tickets (staff)"),
    "manage_tickets": ("tickets", "Reply/update/assign/resolve tickets"),
    "assign_tickets": ("tickets", "Assign tickets to staff"),
    "view_ticket_internal_notes": ("tickets", "View/add internal staff notes"),
}

# Authenticated-user capabilities enforced on request.user ownership only
# (not group-assignable).
USER_CAPABILITIES = {
    "create_ticket": "Create a support ticket",
    "view_own_tickets": "List/open the caller's own tickets",
}

CATALOGUE_CODENAMES = frozenset(PERMISSION_CATALOGUE)

# These account-management capabilities are reserved for Superadmins. They
# remain in the permission catalogue for compatibility with existing groups,
# but a matching direct/group grant never upgrades a Subadmin's role.
SUPERADMIN_ONLY_CODENAMES = frozenset(
    {
        "manage_subadmins",
        "manage_permission_groups",
    }
)


def assignable_codenames():
    """Codenames in the catalogue that exist as Django permissions today."""
    from django.contrib.auth.models import Permission

    existing = set(Permission.objects.values_list("codename", flat=True))
    return CATALOGUE_CODENAMES & existing


def is_assignable(codename: str) -> bool:
    return codename in PERMISSION_CATALOGUE


class IsRole(BasePermission):
    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in self.roles
        )


class IsSuperadmin(IsRole):
    roles = ("superadmin",)


class IsEmployer(IsRole):
    roles = ("employer",)


class IsEmployee(IsRole):
    roles = ("employee",)


class IsSubadmin(IsRole):
    roles = ("subadmin",)


class HasNamedPermission(BasePermission):
    """Checks a Django permission codename. Superadmin bypasses."""

    perm_codename: str = ""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superadmin", False):
            return True
        codename = getattr(view, "required_permission", self.perm_codename)
        if not codename:
            return False
        bare_codename = codename.rsplit(".", 1)[-1]
        if bare_codename in SUPERADMIN_ONLY_CODENAMES and not getattr(
            user, "is_superadmin", False
        ):
            return False
        # Accept either 'app.codename' or plain codename.
        if "." in codename:
            return user.has_perm(codename)
        return user.user_permissions.filter(codename=codename).exists() or (
            user.groups.filter(permissions__codename=codename).exists()
        )
