"""
admin_portal/views.py

Complete Super Admin Management System API.
All views require IsPlatformAdmin permission (role=ADMIN or is_superuser).

Sections:
  1. Dashboard Statistics
  2. User Management
  3. Verification Management
  4. Booking Management
  5. Membership Management
  6. Payments & Finance
  7. Support Tickets
  8. Platform Settings
  9. Audit Log
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from accounts.models import AuditLog, PlatformSetting, SupportTicket
from bookings.models import Booking
from memberships.models import Membership, MembershipPlan
from notifications.email_service import (
    send_account_notification_email,
    send_verification_status_email,
    EmailService,
)
from payments.models import Payment
from verification.models import VerificationRequest

from .audit import log_action
from .permissions import IsPlatformAdmin

User = get_user_model()

# ─────────────────────────────────────────────────────────────────────────────
# Shared auth/permission base
# ─────────────────────────────────────────────────────────────────────────────

class AdminAPIView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsPlatformAdmin]


# =============================================================================
# 1. DASHBOARD STATISTICS
# =============================================================================

class AdminDashboardStatsView(AdminAPIView):
    """GET /api/v1/admin/dashboard/stats/"""

    def get(self, request):
        today = timezone.localdate()
        thirty_days_ago = today - timezone.timedelta(days=30)
        seven_days_ago  = today - timezone.timedelta(days=7)

        # ── Users ─────────────────────────────────────────────────────────────
        total_users     = User.objects.count()
        total_clients   = User.objects.filter(role='CLIENT').count()
        total_trainers  = User.objects.filter(role='TRAINER').count()
        total_gyms      = User.objects.filter(role='GYM').count()
        new_users_30d   = User.objects.filter(
            date_joined__date__gte=thirty_days_ago
        ).count()
        suspended_users = User.objects.filter(is_suspended=True).count()

        # ── Verification ──────────────────────────────────────────────────────
        pending_verifications  = VerificationRequest.objects.filter(
            status='PENDING', payment_fee_paid=True
        ).count()
        approved_verifications = VerificationRequest.objects.filter(
            status='APPROVED'
        ).count()
        rejected_verifications = VerificationRequest.objects.filter(
            status='REJECTED'
        ).count()

        # ── Bookings ──────────────────────────────────────────────────────────
        total_bookings     = Booking.objects.count()
        bookings_today     = Booking.objects.filter(booking_date=today).count()
        bookings_30d       = Booking.objects.filter(
            created_at__date__gte=thirty_days_ago
        ).count()
        cancelled_bookings = Booking.objects.filter(status='CANCELLED').count()

        # ── Revenue ───────────────────────────────────────────────────────────
        confirmed_revenue = Payment.objects.filter(status='SUCCESS').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        revenue_30d = Payment.objects.filter(
            status='SUCCESS',
            paid_at__date__gte=thirty_days_ago
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        pending_payments = Payment.objects.filter(status='PENDING').count()

        # ── Memberships ───────────────────────────────────────────────────────
        active_memberships = Membership.objects.filter(status='ACTIVE').count()
        total_plans        = MembershipPlan.objects.filter(is_active=True).count()

        # ── Support Tickets ───────────────────────────────────────────────────
        open_tickets   = SupportTicket.objects.filter(
            status__in=['OPEN', 'IN_PROGRESS']
        ).count()
        urgent_tickets = SupportTicket.objects.filter(
            status__in=['OPEN', 'IN_PROGRESS'],
            priority='URGENT'
        ).count()

        # ── Recent activity (last 7 days) ─────────────────────────────────────
        recent_users = list(
            User.objects.filter(date_joined__date__gte=seven_days_ago)
            .values('id', 'email', 'first_name', 'last_name', 'role', 'date_joined')
            .order_by('-date_joined')[:10]
        )
        for u in recent_users:
            u['date_joined'] = u['date_joined'].isoformat()

        recent_bookings = list(
            Booking.objects.filter(created_at__date__gte=seven_days_ago)
            .select_related('client', 'trainer__user', 'service')
            .values(
                'id', 'status', 'booking_date',
                'client__email', 'trainer__user__email', 'service__name', 'price'
            )
            .order_by('-created_at')[:10]
        )
        for b in recent_bookings:
            b['price'] = str(b['price'])
            if b['booking_date']:
                b['booking_date'] = b['booking_date'].isoformat()

        return Response({
            'users': {
                'total': total_users,
                'clients': total_clients,
                'trainers': total_trainers,
                'gyms': total_gyms,
                'new_30d': new_users_30d,
                'suspended': suspended_users,
            },
            'verification': {
                'pending': pending_verifications,
                'approved': approved_verifications,
                'rejected': rejected_verifications,
            },
            'bookings': {
                'total': total_bookings,
                'today': bookings_today,
                'new_30d': bookings_30d,
                'cancelled': cancelled_bookings,
            },
            'revenue': {
                'total_confirmed': str(confirmed_revenue),
                'last_30d': str(revenue_30d),
                'pending_payments': pending_payments,
            },
            'memberships': {
                'active': active_memberships,
                'active_plans': total_plans,
            },
            'support': {
                'open_tickets': open_tickets,
                'urgent_tickets': urgent_tickets,
            },
            'recent_users': recent_users,
            'recent_bookings': recent_bookings,
        })


class AdminDashboardChartView(AdminAPIView):
    """GET /api/v1/admin/dashboard/charts/?period=30  → time-series data for Chart.js"""

    def get(self, request):
        period = int(request.query_params.get('period', 30))
        period = min(max(period, 7), 365)  # clamp between 7 and 365

        today = timezone.localdate()
        start = today - timezone.timedelta(days=period - 1)

        # Build date range
        dates = [start + timezone.timedelta(days=i) for i in range(period)]
        labels = [d.strftime('%d %b') for d in dates]

        # User registrations per day
        registrations_qs = (
            User.objects.filter(date_joined__date__gte=start)
            .values('date_joined__date')
            .annotate(count=Count('id'))
        )
        reg_map = {row['date_joined__date']: row['count'] for row in registrations_qs}

        # Bookings per day
        bookings_qs = (
            Booking.objects.filter(created_at__date__gte=start)
            .values('created_at__date')
            .annotate(count=Count('id'))
        )
        book_map = {row['created_at__date']: row['count'] for row in bookings_qs}

        # Revenue per day
        revenue_qs = (
            Payment.objects.filter(status='SUCCESS', paid_at__date__gte=start)
            .values('paid_at__date')
            .annotate(total=Sum('amount'))
        )
        rev_map = {row['paid_at__date']: float(row['total']) for row in revenue_qs}

        registrations = [reg_map.get(d, 0) for d in dates]
        bookings_data  = [book_map.get(d, 0) for d in dates]
        revenue_data   = [rev_map.get(d, 0.0) for d in dates]

        # Role distribution
        role_distribution = list(
            User.objects.values('role').annotate(count=Count('id')).order_by('role')
        )

        # Booking status distribution
        booking_status_dist = list(
            Booking.objects.values('status').annotate(count=Count('id'))
        )

        return Response({
            'period': period,
            'labels': labels,
            'registrations': registrations,
            'bookings': bookings_data,
            'revenue': revenue_data,
            'role_distribution': role_distribution,
            'booking_status_distribution': booking_status_dist,
        })


# =============================================================================
# 2. USER MANAGEMENT
# =============================================================================

class AdminUserListView(AdminAPIView):
    """
    GET  /api/v1/admin/users/
    Query params: role, search, is_suspended, is_active, page, page_size
    """

    def get(self, request):
        qs = User.objects.all().order_by('-date_joined')

        role = request.query_params.get('role')
        if role:
            qs = qs.filter(role=role)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )

        is_suspended = request.query_params.get('is_suspended')
        if is_suspended is not None:
            qs = qs.filter(is_suspended=(is_suspended.lower() == 'true'))

        is_active = request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() == 'true'))

        # Pagination
        page_size = min(int(request.query_params.get('page_size', 25)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        users = list(
            qs[offset:offset + page_size].values(
                'id', 'email', 'first_name', 'last_name', 'role',
                'is_active', 'is_suspended', 'is_email_verified',
                'date_joined', 'suspended_at', 'suspension_reason',
            )
        )
        for u in users:
            u['date_joined'] = u['date_joined'].isoformat() if u['date_joined'] else None
            u['suspended_at'] = u['suspended_at'].isoformat() if u['suspended_at'] else None

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': users,
        })


class AdminUserDetailView(AdminAPIView):
    """GET /api/v1/admin/users/<user_id>/"""

    def get(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Related data counts
        booking_count    = Booking.objects.filter(client=user).count()
        membership_count = Membership.objects.filter(user=user).count()
        payment_total    = Payment.objects.filter(client=user, status='SUCCESS').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')
        ticket_count     = SupportTicket.objects.filter(submitter=user).count()
        verification_qs  = VerificationRequest.objects.filter(user=user).order_by('-created_at')
        verifications    = list(
            verification_qs.values('id', 'verification_type', 'status', 'created_at', 'reviewed_at')
        )
        for v in verifications:
            v['created_at']  = v['created_at'].isoformat() if v['created_at'] else None
            v['reviewed_at'] = v['reviewed_at'].isoformat() if v['reviewed_at'] else None

        return Response({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'phone': getattr(user, 'phone', None),
            'role': user.role,
            'is_active': user.is_active,
            'is_suspended': user.is_suspended,
            'suspension_reason': user.suspension_reason,
            'suspended_at': user.suspended_at.isoformat() if user.suspended_at else None,
            'is_email_verified': user.is_email_verified,
            'is_superuser': user.is_superuser,
            'date_joined': user.date_joined.isoformat() if user.date_joined else None,
            'stats': {
                'booking_count': booking_count,
                'membership_count': membership_count,
                'total_paid': str(payment_total),
                'ticket_count': ticket_count,
            },
            'verifications': verifications,
        })


class AdminUserSuspendView(AdminAPIView):
    """POST /api/v1/admin/users/<user_id>/suspend/"""

    def post(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        if user.is_admin_protected:
            return Response(
                {'detail': 'Cannot suspend admin or superuser accounts.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response(
                {'detail': 'A suspension reason is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_suspended = True
        user.suspension_reason = reason
        user.suspended_at = timezone.now()
        user.save(update_fields=['is_suspended', 'suspension_reason', 'suspended_at'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.USER_SUSPEND,
            target_user=user,
            object_repr=user.email,
            detail=f'Reason: {reason}',
            request=request,
        )

        send_account_notification_email(
            user=user,
            title='Your Fittner Account Has Been Suspended',
            message=(
                f'Your account has been temporarily suspended by a platform administrator.\n\n'
                f'Reason: {reason}\n\n'
                f'If you believe this is a mistake, please contact our support team.'
            ),
        )

        return Response({'detail': 'User suspended successfully.'})


class AdminUserUnsuspendView(AdminAPIView):
    """POST /api/v1/admin/users/<user_id>/unsuspend/"""

    def post(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        user.is_suspended = False
        user.suspension_reason = ''
        user.suspended_at = None
        user.save(update_fields=['is_suspended', 'suspension_reason', 'suspended_at'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.USER_UNSUSPEND,
            target_user=user,
            object_repr=user.email,
            detail='Account suspension lifted.',
            request=request,
        )

        send_account_notification_email(
            user=user,
            title='Your Fittner Account Has Been Reinstated',
            message='Your account suspension has been lifted. You can now log in and use Fittner as normal.',
            action_url='http://127.0.0.1:8000/',
            action_text='Go to Fittner',
        )

        return Response({'detail': 'User unsuspended successfully.'})


class AdminUserDeactivateView(AdminAPIView):
    """POST /api/v1/admin/users/<user_id>/deactivate/"""

    def post(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        if user.is_admin_protected:
            return Response(
                {'detail': 'Cannot deactivate admin or superuser accounts.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        user.is_active = False
        user.save(update_fields=['is_active'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.USER_DEACTIVATE,
            target_user=user,
            object_repr=user.email,
            request=request,
        )

        return Response({'detail': 'User deactivated.'})


class AdminUserActivateView(AdminAPIView):
    """POST /api/v1/admin/users/<user_id>/activate/"""

    def post(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        user.is_active = True
        user.save(update_fields=['is_active'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.USER_ACTIVATE,
            target_user=user,
            object_repr=user.email,
            request=request,
        )

        return Response({'detail': 'User activated.'})


# =============================================================================
# 3. VERIFICATION MANAGEMENT
# =============================================================================

class AdminVerificationListView(AdminAPIView):
    """
    GET /api/v1/admin/verifications/
    Query params: status, type, page, page_size
    """

    def get(self, request):
        qs = VerificationRequest.objects.select_related('user').order_by('-created_at')

        vtype = request.query_params.get('type')
        if vtype:
            qs = qs.filter(verification_type=vtype)

        vstatus = request.query_params.get('status')
        if vstatus:
            qs = qs.filter(status=vstatus)
        else:
            # Default: show payment-confirmed requests only
            qs = qs.filter(payment_fee_paid=True)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(user__email__icontains=search) |
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search)
            )

        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        results = []
        for vr in qs[offset:offset + page_size]:
            results.append({
                'id': vr.id,
                'user_id': vr.user_id,
                'user_email': vr.user.email,
                'user_name': f'{vr.user.first_name} {vr.user.last_name}'.strip(),
                'verification_type': vr.verification_type,
                'status': vr.status,
                'payment_fee_paid': vr.payment_fee_paid,
                'document_name': vr.document_name,
                'document_url': vr.document.url if vr.document else None,
                'admin_notes': vr.admin_notes,
                'reviewed_at': vr.reviewed_at.isoformat() if vr.reviewed_at else None,
                'created_at': vr.created_at.isoformat(),
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': results,
        })


class AdminVerificationActionView(AdminAPIView):
    """
    POST /api/v1/admin/verifications/<vr_id>/action/
    Body: { "action": "APPROVE" | "REJECT" | "REVOKE", "reason": "..." }
    """

    def post(self, request, vr_id):
        try:
            vr = VerificationRequest.objects.select_related('user').get(pk=vr_id)
        except VerificationRequest.DoesNotExist:
            return Response({'detail': 'Verification request not found.'}, status=status.HTTP_404_NOT_FOUND)

        action = request.data.get('action', '').upper()
        reason = request.data.get('reason', '').strip()

        if action not in ('APPROVE', 'REJECT', 'REVOKE'):
            return Response(
                {'detail': 'action must be APPROVE, REJECT, or REVOKE.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action in ('REJECT', 'REVOKE') and not reason:
            return Response(
                {'detail': f'A reason is required for {action}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        vr.admin_notes = reason
        vr.reviewed_at = timezone.now()

        if action == 'APPROVE':
            vr.status = VerificationRequest.Status.APPROVED
            audit_action = AuditLog.Action.VERIFICATION_APPROVE
        elif action == 'REJECT':
            vr.status = VerificationRequest.Status.REJECTED
            audit_action = AuditLog.Action.VERIFICATION_REJECT
        elif action == 'REVOKE':
            vr.status = VerificationRequest.Status.REJECTED
            audit_action = AuditLog.Action.VERIFICATION_REVOKE
            # Also strip is_verified from the profile
            if vr.verification_type == 'TRAINER':
                from trainers.models import TrainerProfile
                TrainerProfile.objects.filter(user=vr.user).update(is_verified=False)
            elif vr.verification_type == 'GYM':
                from gyms.models import GymProfile
                GymProfile.objects.filter(owner=vr.user).update(is_verified=False)

        vr.save()

        log_action(
            admin_user=request.user,
            action=audit_action,
            target_user=vr.user,
            object_repr=str(vr),
            detail=reason,
            request=request,
        )

        send_verification_status_email(vr)

        return Response({
            'detail': f'Verification request {action.lower()}d successfully.',
            'new_status': vr.status,
        })


# =============================================================================
# 4. BOOKING MANAGEMENT
# =============================================================================

class AdminBookingListView(AdminAPIView):
    """
    GET /api/v1/admin/bookings/
    Query params: status, date_from, date_to, search, page, page_size
    """

    def get(self, request):
        qs = Booking.objects.select_related(
            'client', 'trainer__user', 'service'
        ).order_by('-created_at')

        bstatus = request.query_params.get('status')
        if bstatus:
            qs = qs.filter(status=bstatus)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(booking_date__gte=parse_date(date_from))

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(booking_date__lte=parse_date(date_to))

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(client__email__icontains=search) |
                Q(trainer__user__email__icontains=search)
            )

        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        results = []
        for b in qs[offset:offset + page_size]:
            results.append({
                'id': b.id,
                'client_email': b.client.email,
                'client_name': f'{b.client.first_name} {b.client.last_name}'.strip(),
                'trainer_email': b.trainer.user.email if b.trainer and b.trainer.user else None,
                'service_name': b.service.name if b.service else None,
                'booking_date': b.booking_date.isoformat() if b.booking_date else None,
                'start_time': str(b.start_time) if b.start_time else None,
                'end_time': str(b.end_time) if b.end_time else None,
                'price': str(b.price),
                'status': b.status,
                'cancellation_reason': b.cancellation_reason,
                'notes': b.notes,
                'created_at': b.created_at.isoformat(),
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': results,
        })


class AdminBookingCancelView(AdminAPIView):
    """POST /api/v1/admin/bookings/<booking_id>/cancel/"""

    def post(self, request, booking_id):
        try:
            booking = Booking.objects.select_related('client', 'trainer__user').get(pk=booking_id)
        except Booking.DoesNotExist:
            return Response({'detail': 'Booking not found.'}, status=status.HTTP_404_NOT_FOUND)

        if booking.status in ('CANCELLED', 'COMPLETED'):
            return Response(
                {'detail': f'Cannot cancel a booking with status {booking.status}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response(
                {'detail': 'A cancellation reason is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        booking.status = 'CANCELLED'
        booking.cancellation_reason = f'[Admin] {reason}'
        booking.save(update_fields=['status', 'cancellation_reason'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.BOOKING_CANCEL,
            target_user=booking.client,
            object_repr=f'Booking #{booking.id}',
            detail=reason,
            request=request,
        )

        from notifications.email_service import send_booking_status_email
        send_booking_status_email(booking)

        return Response({'detail': 'Booking cancelled successfully.'})


# =============================================================================
# 5. MEMBERSHIP MANAGEMENT
# =============================================================================

class AdminMembershipPlanListView(AdminAPIView):
    """GET /api/v1/admin/membership-plans/"""

    def get(self, request):
        plans = MembershipPlan.objects.annotate(
            subscriber_count=Count('memberships')
        ).order_by('-created_at')
        results = []
        for p in plans:
            results.append({
                'id': p.id,
                'name': p.name,
                'description': p.description,
                'price': str(p.price),
                'duration_months': p.duration_months,
                'is_active': p.is_active,
                'subscriber_count': p.subscriber_count,
                'created_at': p.created_at.isoformat(),
            })
        return Response({'results': results})


class AdminMembershipPlanCreateView(AdminAPIView):
    """POST /api/v1/admin/membership-plans/create/"""

    def post(self, request):
        name = request.data.get('name', '').strip()
        price = request.data.get('price')
        duration_months = request.data.get('duration_months')
        description = request.data.get('description', '').strip()

        if not name or not price or not duration_months:
            return Response(
                {'detail': 'name, price, and duration_months are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            price = Decimal(str(price))
            duration_months = int(duration_months)
        except Exception:
            return Response(
                {'detail': 'Invalid price or duration_months value.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan = MembershipPlan.objects.create(
            name=name,
            description=description,
            price=price,
            duration_months=duration_months,
        )

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.MEMBERSHIP_PLAN_CREATE,
            object_repr=f'Plan: {plan.name}',
            detail=f'Price: ₹{price}, Duration: {duration_months} months',
            request=request,
        )

        return Response({
            'detail': 'Membership plan created.',
            'id': plan.id,
        }, status=status.HTTP_201_CREATED)


class AdminMembershipPlanEditView(AdminAPIView):
    """PATCH /api/v1/admin/membership-plans/<plan_id>/edit/"""

    def patch(self, request, plan_id):
        try:
            plan = MembershipPlan.objects.get(pk=plan_id)
        except MembershipPlan.DoesNotExist:
            return Response({'detail': 'Plan not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Only update fields that are sent — existing subscribers keep old price
        changed_fields = []
        if 'name' in request.data:
            plan.name = request.data['name'].strip()
            changed_fields.append('name')
        if 'description' in request.data:
            plan.description = request.data['description']
            changed_fields.append('description')
        if 'price' in request.data:
            plan.price = Decimal(str(request.data['price']))
            changed_fields.append('price')
        if 'duration_months' in request.data:
            plan.duration_months = int(request.data['duration_months'])
            changed_fields.append('duration_months')
        if 'is_active' in request.data:
            plan.is_active = bool(request.data['is_active'])
            changed_fields.append('is_active')

        plan.save()

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.MEMBERSHIP_PLAN_EDIT,
            object_repr=f'Plan #{plan.id}: {plan.name}',
            detail=f'Updated fields: {", ".join(changed_fields)}',
            request=request,
        )

        return Response({'detail': 'Membership plan updated.', 'changed_fields': changed_fields})


class AdminMembershipListView(AdminAPIView):
    """GET /api/v1/admin/memberships/ — list active user subscriptions"""

    def get(self, request):
        qs = Membership.objects.select_related('user', 'plan').order_by('-created_at')

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(Q(user__email__icontains=search))

        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        results = []
        for m in qs[offset:offset + page_size]:
            results.append({
                'id': m.id,
                'user_id': m.user_id,
                'user_email': m.user.email,
                'plan_id': m.plan_id,
                'plan_name': m.plan.name,
                'plan_price': str(m.plan.price),
                'status': m.status,
                'start_date': m.start_date.isoformat() if m.start_date else None,
                'end_date': m.end_date.isoformat() if m.end_date else None,
                'auto_renew': m.auto_renew,
                'is_current': m.is_current,
                'created_at': m.created_at.isoformat(),
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': results,
        })


class AdminMembershipCancelView(AdminAPIView):
    """POST /api/v1/admin/memberships/<membership_id>/cancel/"""

    def post(self, request, membership_id):
        try:
            membership = Membership.objects.select_related('user', 'plan').get(pk=membership_id)
        except Membership.DoesNotExist:
            return Response({'detail': 'Membership not found.'}, status=status.HTTP_404_NOT_FOUND)

        if membership.status == 'CANCELLED':
            return Response({'detail': 'Membership is already cancelled.'}, status=status.HTTP_400_BAD_REQUEST)

        membership.status = 'CANCELLED'
        membership.save(update_fields=['status'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.MEMBERSHIP_CANCEL,
            target_user=membership.user,
            object_repr=f'Membership #{membership.id} ({membership.plan.name})',
            detail=request.data.get('reason', ''),
            request=request,
        )

        return Response({'detail': 'Membership cancelled.'})


# =============================================================================
# 6. PAYMENTS & FINANCE
# =============================================================================

class AdminPaymentListView(AdminAPIView):
    """GET /api/v1/admin/payments/"""

    def get(self, request):
        qs = Payment.objects.select_related('client').order_by('-created_at')

        pstatus = request.query_params.get('status')
        if pstatus:
            qs = qs.filter(status=pstatus)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(client__email__icontains=search) |
                Q(transaction_id__icontains=search)
            )

        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        # Aggregate totals
        totals = Payment.objects.aggregate(
            total_confirmed=Sum('amount', filter=Q(status='SUCCESS')),
            total_pending=Count('id', filter=Q(status='PENDING')),
        )

        results = []
        for p in qs[offset:offset + page_size]:
            results.append({
                'id': p.id,
                'client_email': p.client.email,
                'amount': str(p.amount),
                'currency': p.currency,
                'status': p.status,
                'method': p.method,
                'transaction_id': p.transaction_id,
                'booking_id': p.booking_id,
                'membership_plan_id': p.membership_plan_id,
                'verification_request_id': p.verification_request_id,
                'paid_at': p.paid_at.isoformat() if p.paid_at else None,
                'created_at': p.created_at.isoformat(),
                'notes': p.notes,
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'totals': {
                'confirmed_revenue': str(totals['total_confirmed'] or 0),
                'pending_count': totals['total_pending'],
            },
            'results': results,
        })


# =============================================================================
# 7. SUPPORT TICKETS
# =============================================================================

class AdminTicketListView(AdminAPIView):
    """GET /api/v1/admin/tickets/"""

    def get(self, request):
        qs = SupportTicket.objects.select_related('submitter', 'assigned_admin').order_by('-created_at')

        tstatus = request.query_params.get('status')
        if tstatus:
            qs = qs.filter(status=tstatus)

        category = request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)

        priority = request.query_params.get('priority')
        if priority:
            qs = qs.filter(priority=priority)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(subject__icontains=search) |
                Q(submitter__email__icontains=search)
            )

        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        results = []
        for t in qs[offset:offset + page_size]:
            results.append({
                'id': t.id,
                'submitter_email': t.submitter.email,
                'submitter_name': f'{t.submitter.first_name} {t.submitter.last_name}'.strip(),
                'submitter_role': t.submitter.role,
                'category': t.category,
                'priority': t.priority,
                'status': t.status,
                'subject': t.subject,
                'description': t.description,
                'admin_reply': t.admin_reply,
                'assigned_admin_email': t.assigned_admin.email if t.assigned_admin else None,
                'resolved_at': t.resolved_at.isoformat() if t.resolved_at else None,
                'created_at': t.created_at.isoformat(),
                'updated_at': t.updated_at.isoformat(),
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': results,
        })


class AdminTicketCreateView(APIView):
    """
    POST /api/v1/admin/tickets/create/ — users submit tickets via this endpoint
    Accessible to all authenticated users (CLIENT, TRAINER, GYM, ADMIN).
    """
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        subject  = request.data.get('subject', '').strip()
        description = request.data.get('description', '').strip()
        category = request.data.get('category', 'OTHER')
        priority = request.data.get('priority', 'MEDIUM')

        if not subject or not description:
            return Response(
                {'detail': 'subject and description are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ticket = SupportTicket.objects.create(
            submitter=user,
            subject=subject,
            description=description,
            category=category,
            priority=priority,
        )

        return Response({
            'detail': 'Support ticket submitted successfully.',
            'ticket_id': ticket.id,
        }, status=status.HTTP_201_CREATED)


class AdminTicketReplyView(AdminAPIView):
    """POST /api/v1/admin/tickets/<ticket_id>/reply/"""

    def post(self, request, ticket_id):
        try:
            ticket = SupportTicket.objects.select_related('submitter').get(pk=ticket_id)
        except SupportTicket.DoesNotExist:
            return Response({'detail': 'Ticket not found.'}, status=status.HTTP_404_NOT_FOUND)

        reply = request.data.get('reply', '').strip()
        if not reply:
            return Response({'detail': 'reply is required.'}, status=status.HTTP_400_BAD_REQUEST)

        new_status = request.data.get('status', ticket.status)
        ticket.admin_reply = reply
        ticket.status = new_status
        ticket.assigned_admin = request.user
        if new_status in ('RESOLVED', 'CLOSED') and not ticket.resolved_at:
            ticket.resolved_at = timezone.now()
        ticket.save(update_fields=['admin_reply', 'status', 'assigned_admin', 'resolved_at', 'updated_at'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.TICKET_REPLY,
            target_user=ticket.submitter,
            object_repr=f'Ticket #{ticket.id}: {ticket.subject[:60]}',
            detail=f'New status: {new_status}',
            request=request,
        )

        # Notify submitter
        send_account_notification_email(
            user=ticket.submitter,
            title=f'Support Ticket #{ticket.id} — Update from Fittner',
            message=(
                f'An admin has replied to your support ticket:\n\n'
                f'"{reply}"\n\n'
                f'Ticket Status: {new_status}'
            ),
        )

        return Response({'detail': 'Reply sent.', 'ticket_status': new_status})


class AdminTicketCloseView(AdminAPIView):
    """POST /api/v1/admin/tickets/<ticket_id>/close/"""

    def post(self, request, ticket_id):
        try:
            ticket = SupportTicket.objects.get(pk=ticket_id)
        except SupportTicket.DoesNotExist:
            return Response({'detail': 'Ticket not found.'}, status=status.HTTP_404_NOT_FOUND)

        ticket.status = 'CLOSED'
        ticket.resolved_at = ticket.resolved_at or timezone.now()
        ticket.save(update_fields=['status', 'resolved_at'])

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.TICKET_CLOSE,
            object_repr=f'Ticket #{ticket.id}',
            request=request,
        )

        return Response({'detail': 'Ticket closed.'})


# =============================================================================
# 8. PLATFORM SETTINGS
# =============================================================================

class AdminPlatformSettingsView(AdminAPIView):
    """GET /api/v1/admin/settings/"""

    def get(self, request):
        settings_qs = PlatformSetting.objects.all()
        results = list(
            settings_qs.values('id', 'key', 'value', 'description', 'is_public', 'updated_at')
        )
        for s in results:
            s['updated_at'] = s['updated_at'].isoformat()
        return Response({'results': results})


class AdminPlatformSettingUpdateView(AdminAPIView):
    """PATCH /api/v1/admin/settings/<setting_id>/"""

    def patch(self, request, setting_id):
        try:
            setting = PlatformSetting.objects.get(pk=setting_id)
        except PlatformSetting.DoesNotExist:
            return Response({'detail': 'Setting not found.'}, status=status.HTTP_404_NOT_FOUND)

        old_value = setting.value
        new_value = request.data.get('value', '').strip()
        if not new_value:
            return Response({'detail': 'value is required.'}, status=status.HTTP_400_BAD_REQUEST)

        setting.value = new_value
        if 'description' in request.data:
            setting.description = request.data['description']
        setting.save()

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.SETTING_CHANGE,
            object_repr=setting.key,
            detail=f'{old_value} → {new_value}',
            request=request,
        )

        return Response({'detail': 'Setting updated.', 'key': setting.key, 'value': setting.value})


class AdminPlatformSettingCreateView(AdminAPIView):
    """POST /api/v1/admin/settings/create/"""

    def post(self, request):
        key         = request.data.get('key', '').strip().upper()
        value       = request.data.get('value', '').strip()
        description = request.data.get('description', '').strip()
        is_public   = bool(request.data.get('is_public', False))

        if not key or not value:
            return Response({'detail': 'key and value are required.'}, status=status.HTTP_400_BAD_REQUEST)

        setting, created = PlatformSetting.objects.get_or_create(
            key=key,
            defaults={'value': value, 'description': description, 'is_public': is_public}
        )
        if not created:
            return Response(
                {'detail': f'Setting with key "{key}" already exists.'},
                status=status.HTTP_409_CONFLICT,
            )

        log_action(
            admin_user=request.user,
            action=AuditLog.Action.SETTING_CHANGE,
            object_repr=f'New: {key}',
            detail=f'Value: {value}',
            request=request,
        )

        return Response({'detail': 'Setting created.', 'id': setting.id}, status=status.HTTP_201_CREATED)


# =============================================================================
# 9. AUDIT LOG
# =============================================================================

class AdminAuditLogView(AdminAPIView):
    """GET /api/v1/admin/audit-log/"""

    def get(self, request):
        qs = AuditLog.objects.select_related('admin', 'target_user').order_by('-created_at')

        action = request.query_params.get('action')
        if action:
            qs = qs.filter(action=action)

        admin_id = request.query_params.get('admin_id')
        if admin_id:
            qs = qs.filter(admin_id=admin_id)

        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(object_repr__icontains=search) |
                Q(detail__icontains=search) |
                Q(admin__email__icontains=search)
            )

        page_size = min(int(request.query_params.get('page_size', 25)), 100)
        page      = max(int(request.query_params.get('page', 1)), 1)
        offset    = (page - 1) * page_size
        total     = qs.count()

        results = []
        for entry in qs[offset:offset + page_size]:
            results.append({
                'id': entry.id,
                'action': entry.action,
                'admin_email': entry.admin.email if entry.admin else None,
                'target_user_email': entry.target_user.email if entry.target_user else None,
                'object_repr': entry.object_repr,
                'detail': entry.detail,
                'ip_address': entry.ip_address,
                'created_at': entry.created_at.isoformat(),
            })

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': results,
        })
