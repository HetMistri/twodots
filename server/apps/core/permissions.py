"""Permission helpers. Deny by default."""

from rest_framework.permissions import BasePermission


class IsRole(BasePermission):
    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.roles)


class IsSuperadmin(IsRole):
    roles = ("superadmin",)


class IsEmployer(IsRole):
    roles = ("employer",)


class IsEmployee(IsRole):
    roles = ("employee",)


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
        # Accept either 'app.codename' or plain codename.
        if "." in codename:
            return user.has_perm(codename)
        return user.user_permissions.filter(codename=codename).exists() or (
            user.groups.filter(permissions__codename=codename).exists()
        )
