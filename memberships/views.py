from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import MembershipPlan, Membership
from .serializers import (
    MembershipPlanSerializer,
    MembershipSerializer,
)


class MembershipPlanListView(generics.ListAPIView):
    serializer_class = MembershipPlanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MembershipPlan.objects.filter(
            is_active=True
        ).order_by('price')


class MembershipListView(generics.ListAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Membership.objects
            .filter(user=self.request.user)
            .select_related('plan')
            .order_by('-created_at')
        )


class MembershipDetailView(generics.RetrieveAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Membership.objects
            .filter(user=self.request.user)
            .select_related('plan')
        )