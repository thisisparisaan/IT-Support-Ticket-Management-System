from rest_framework.permissions import BasePermission, SAFE_METHODS
from accounts.models import User


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role == User.Role.ADMIN
        )


class TicketPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.role == User.Role.ADMIN:
            return True

        if view.action == 'create':
            return user.role == User.Role.CUSTOMER

        return user.role in (User.Role.CUSTOMER, User.Role.EXPERT)

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.role == User.Role.ADMIN:
            return True

        if user.role == User.Role.CUSTOMER:
            return (
                obj.customer_id == user.id
                and request.method in SAFE_METHODS
            )

        if user.role == User.Role.EXPERT:
            is_assigned_expert = obj.assigned_to_id == user.id
            can_view = request.method in SAFE_METHODS
            can_update = view.action in ('update', 'partial_update')
            return is_assigned_expert and (can_view or can_update)

        return False
