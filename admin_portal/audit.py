"""
admin_portal/audit.py

Convenience helper for recording admin audit log entries.
"""

from accounts.models import AuditLog


def log_action(
    admin_user,
    action: str,
    target_user=None,
    object_repr: str = '',
    detail: str = '',
    request=None,
) -> AuditLog:
    """
    Create an immutable AuditLog entry for an admin action.

    :param admin_user: The User performing the action.
    :param action:     AuditLog.Action choice value.
    :param target_user: The User affected (if any).
    :param object_repr: Short text representation of the affected object.
    :param detail:     Additional human-readable detail.
    :param request:    DRF/Django request object — used to capture IP address.
    :return: Created AuditLog instance.
    """
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            ip = x_forwarded.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')

    return AuditLog.objects.create(
        admin=admin_user,
        action=action,
        target_user=target_user,
        object_repr=object_repr or '',
        detail=detail or '',
        ip_address=ip,
    )
