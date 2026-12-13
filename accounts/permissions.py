from rest_framework.permissions import BasePermission
from .models import User


class IsClient(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.CLIENT
        )


class IsClientOrTrainer(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in (
                User.Role.CLIENT,
                User.Role.TRAINER,
            )
        )


class IsTrainer(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.TRAINER
        )


class IsGym(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.GYM
        )


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_staff
                or request.user.is_superuser
                or request.user.role == User.Role.ADMIN
            )
        )


class IsGymOrAdminReadOnly(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in ('GET', 'HEAD', 'OPTIONS') and user.role == User.Role.CLIENT:
            return True
        if user.role == User.Role.GYM:
            return True
        return (
            request.method in ('GET', 'HEAD', 'OPTIONS')
            and (
                user.is_staff
                or user.is_superuser
                or user.role == User.Role.ADMIN
            )
        )