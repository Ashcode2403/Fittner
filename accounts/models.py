from datetime import timedelta
import hashlib
import secrets

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils import timezone


class CustomUserManager(UserManager):

    def create_user(
        self,
        username=None,
        email=None,
        password=None,
        **extra_fields
    ):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)

        user = self.model(
            username=username,
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        username=None,
        email=None,
        password=None,
        **extra_fields
    ):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            username=username,
            email=email,
            password=password,
            **extra_fields
        )


class User(AbstractUser):

    class Role(models.TextChoices):
        CLIENT = "CLIENT", "Client"
        TRAINER = "TRAINER", "Trainer"
        GYM = "GYM", "Gym"
        ADMIN = "ADMIN", "Admin"

    # Keep username field from AbstractUser,
    # but make it optional because email is used for login.
    username = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    email = models.EmailField(
        unique=True,
        db_index=True,
    )

    phone = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
        db_index=True,
    )

    is_email_verified = models.BooleanField(
        default=False
    )

    # ── Admin Governance Fields ───────────────────────────────────────────────
    is_suspended = models.BooleanField(
        default=False,
        help_text='True when account has been suspended by an admin.'
    )

    suspension_reason = models.TextField(
        blank=True,
        help_text='Reason provided by admin when suspending account.'
    )

    suspended_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp when suspension was applied.'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    @property
    def is_admin_protected(self):
        """Superusers and is_staff users cannot be deactivated/suspended via admin UI."""
        return self.is_superuser or self.role == 'ADMIN'


class GoogleIdentity(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='google_identity',
    )
    subject = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Google identity - {self.user.email}'


class OTPVerification(models.Model):

    class Purpose(models.TextChoices):
        EMAIL_VERIFICATION = (
            "EMAIL_VERIFICATION",
            "Email Verification",
        )

        PASSWORD_RESET = (
            "PASSWORD_RESET",
            "Password Reset",
        )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="otp_verifications",
    )

    otp_hash = models.CharField(
        max_length=128
    )

    purpose = models.CharField(
        max_length=30,
        choices=Purpose.choices,
    )

    expires_at = models.DateTimeField()

    attempts = models.PositiveIntegerField(
        default=0
    )

    is_used = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} - {self.purpose}"

    @staticmethod
    def generate_otp():
        return f"{secrets.randbelow(1_000_000):06d}"

    @staticmethod
    def hash_otp(otp):
        return hashlib.sha256(
            otp.encode()
        ).hexdigest()

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def set_expiry(self):
        self.expires_at = (
            timezone.now() + timedelta(minutes=10)
        )


# ─────────────────────────────────────────────────────────────────────────────
# Admin Audit Log — immutable, append-only record of admin actions
# ─────────────────────────────────────────────────────────────────────────────

class AuditLog(models.Model):
    """
    Append-only audit record of significant admin actions.
    Records are never deleted or updated — only created.
    """

    class Action(models.TextChoices):
        USER_SUSPEND        = 'USER_SUSPEND',        'User Suspended'
        USER_UNSUSPEND      = 'USER_UNSUSPEND',      'User Unsuspended'
        USER_DEACTIVATE     = 'USER_DEACTIVATE',     'User Deactivated'
        USER_ACTIVATE       = 'USER_ACTIVATE',       'User Activated'
        VERIFICATION_APPROVE  = 'VERIFICATION_APPROVE',  'Verification Approved'
        VERIFICATION_REJECT   = 'VERIFICATION_REJECT',   'Verification Rejected'
        VERIFICATION_REVOKE   = 'VERIFICATION_REVOKE',   'Verification Revoked'
        BOOKING_CANCEL      = 'BOOKING_CANCEL',      'Booking Cancelled'
        MEMBERSHIP_PLAN_CREATE = 'MEMBERSHIP_PLAN_CREATE', 'Membership Plan Created'
        MEMBERSHIP_PLAN_EDIT   = 'MEMBERSHIP_PLAN_EDIT',   'Membership Plan Edited'
        MEMBERSHIP_CANCEL   = 'MEMBERSHIP_CANCEL',   'Membership Cancelled'
        TICKET_REPLY        = 'TICKET_REPLY',        'Support Ticket Reply'
        TICKET_CLOSE        = 'TICKET_CLOSE',        'Support Ticket Closed'
        SETTING_CHANGE      = 'SETTING_CHANGE',      'Platform Setting Changed'
        OTHER               = 'OTHER',               'Other'

    admin = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
        help_text='Admin who performed the action.',
    )

    action = models.CharField(
        max_length=40,
        choices=Action.choices,
        db_index=True,
    )

    target_user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs_received',
        help_text='User account affected by this action (if any).',
    )

    object_repr = models.CharField(
        max_length=255,
        blank=True,
        help_text='Short text description of the affected object.',
    )

    detail = models.TextField(
        blank=True,
        help_text='Additional human-readable detail about the action.',
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'

    def __str__(self):
        admin_email = self.admin.email if self.admin else 'System'
        return f'[{self.created_at:%Y-%m-%d %H:%M}] {admin_email} → {self.action}'

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError('AuditLog records are immutable and cannot be edited.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError('AuditLog records cannot be deleted.')


# ─────────────────────────────────────────────────────────────────────────────
# Platform Settings — key/value store for configurable platform parameters
# ─────────────────────────────────────────────────────────────────────────────

class PlatformSetting(models.Model):
    """
    Server-side configurable platform settings stored in the database.
    Admins can update values through the admin portal; code reads via get_setting().
    """

    key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text='Unique identifier for the setting (e.g. VERIFICATION_FEE_INR).',
    )

    value = models.TextField(
        help_text='String representation of the setting value.',
    )

    description = models.CharField(
        max_length=255,
        blank=True,
        help_text='Human-readable description shown in the admin UI.',
    )

    is_public = models.BooleanField(
        default=False,
        help_text='If True, value is exposed via public API for frontend use.',
    )

    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['key']
        verbose_name = 'Platform Setting'
        verbose_name_plural = 'Platform Settings'

    def __str__(self):
        return f'{self.key} = {self.value}'

    @classmethod
    def get(cls, key: str, default=None):
        """Retrieve a setting value by key, returning default if absent."""
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default


# ─────────────────────────────────────────────────────────────────────────────
# Support Tickets — submitted by Clients, Trainers, or Gyms; managed by Admin
# ─────────────────────────────────────────────────────────────────────────────

class SupportTicket(models.Model):

    class Category(models.TextChoices):
        BILLING     = 'BILLING',     'Billing & Payments'
        BOOKING     = 'BOOKING',     'Booking Issue'
        ACCOUNT     = 'ACCOUNT',     'Account & Access'
        VERIFICATION = 'VERIFICATION', 'Verification'
        TECHNICAL   = 'TECHNICAL',   'Technical Problem'
        OTHER       = 'OTHER',       'Other'

    class Status(models.TextChoices):
        OPEN        = 'OPEN',       'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        RESOLVED    = 'RESOLVED',   'Resolved'
        CLOSED      = 'CLOSED',     'Closed'

    class Priority(models.TextChoices):
        LOW    = 'LOW',    'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH   = 'HIGH',   'High'
        URGENT = 'URGENT', 'Urgent'

    submitter = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='support_tickets',
    )

    assigned_admin = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets',
    )

    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
        db_index=True,
    )

    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )

    subject = models.CharField(max_length=255)

    description = models.TextField()

    admin_reply = models.TextField(
        blank=True,
        help_text='Latest reply from an admin.',
    )

    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Support Ticket'
        verbose_name_plural = 'Support Tickets'

    def __str__(self):
        return f'#{self.id} [{self.status}] {self.subject[:60]}'