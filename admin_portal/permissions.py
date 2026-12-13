"""
admin_portal/permissions.py

Permission classes for the Super Admin Management System.
All admin API endpoints must use IsPlatformAdmin.
"""

from rest_framework.permissions import BasePermission


class IsPlatformAdmin(BasePermission):
    """
    Allow access only to users whose role is ADMIN or who are Django superusers.
    Requires JWT authentication (IsAuthenticated is implied by checking request.user).
    """

    message = 'Access restricted to platform administrators.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.is_superuser or getattr(user, 'role', '') == 'ADMIN'
