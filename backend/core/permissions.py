from rest_framework.permissions import BasePermission

from core.models import Role


def get_user_role_code(user) -> str | None:
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return Role.ADMIN
    return user.role.code if getattr(user, 'role', None) else None


class RoleBasedPermission(BasePermission):
    """Base permission checking membership in allowed role codes."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        role_code = get_user_role_code(request.user)
        return role_code in self.allowed_roles


class IsAdminRole(RoleBasedPermission):
    allowed_roles = (Role.ADMIN,)


class IsAdminOrAnalyst(RoleBasedPermission):
    allowed_roles = (Role.ADMIN, Role.DATA_ANALYST)


class IsAdminOrManager(RoleBasedPermission):
    allowed_roles = (Role.ADMIN, Role.BUSINESS_MANAGER)


class IsAnyPlatformRole(RoleBasedPermission):
    allowed_roles = (Role.ADMIN, Role.BUSINESS_MANAGER, Role.DATA_ANALYST)


class IsOwnerOrAdmin(BasePermission):
    """Object-level permission restricting access to owner/recipient or Admin."""

    def has_object_permission(self, request, view, obj) -> bool:
        if get_user_role_code(request.user) == Role.ADMIN:
            return True
        if hasattr(obj, 'owner_id'):
            return obj.owner_id == request.user.id
        if hasattr(obj, 'recipient_id'):
            return obj.recipient_id == request.user.id
        return False
