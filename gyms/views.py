from rest_framework import generics
from django.conf import settings
from accounts.permissions import IsGym, IsGymOrAdminReadOnly

from trainers.models import TrainerProfile

from .models import GymProfile, GymTrainer
from .serializers import (
    GymProfileSerializer,
    GymTrainerSerializer,
)


class GymListCreateView(generics.ListCreateAPIView):
    serializer_class = GymProfileSerializer
    permission_classes = [IsGymOrAdminReadOnly]

    def get_queryset(self):
        return (
            GymProfile.objects
            .filter(is_active=True)
            .select_related('owner')
            .prefetch_related('gym_trainers')
            .order_by('-created_at')
        )

    def perform_create(self, serializer):
        serializer.save(
            owner=self.request.user
        )


class GymDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = GymProfileSerializer
    permission_classes = [IsGymOrAdminReadOnly]

    def get_queryset(self):
        return GymProfile.objects.filter(
            is_active=True
        ).select_related('owner').prefetch_related(
            'gym_trainers'
        )

    def perform_update(self, serializer):
        gym = self.get_object()

        if gym.owner != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only edit your own gym.'
            )

        serializer.save()

    def perform_destroy(self, instance):
        if instance.owner != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only delete your own gym.'
            )

        instance.delete()


class GymTrainerListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = GymTrainerSerializer
    permission_classes = [IsGymOrAdminReadOnly]

    def get_queryset(self):
        gym_id = self.kwargs['gym_id']

        return (
            GymTrainer.objects
            .filter(
                gym_id=gym_id,
                gym__is_active=True
            )
            .select_related(
                'gym',
                'trainer__user'
            )
        )

    def perform_create(self, serializer):
        gym = GymProfile.objects.filter(
            id=self.kwargs['gym_id'],
            owner=self.request.user,
            is_active=True
        ).first()

        if not gym:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only manage trainers for your own gym.'
            )

        serializer.save(gym=gym)


class GymTrainerDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = GymTrainerSerializer
    permission_classes = [IsGym]

    def get_queryset(self):
        return GymTrainer.objects.filter(
            gym__owner=self.request.user,
            gym__is_active=True
        ).select_related(
            'gym',
            'trainer__user'
        )


from django.shortcuts import render

def gym_login_page(request):
    return render(
        request,
        "auth/gym/login.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )

def gym_register_page(request):
    return render(
        request,
        "auth/gym/register.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )

def gym_dashboard_page(request):
    return render(request, "gym/dashboard.html")

def gym_profile_page(request):
    return render(request, "gym/profile.html")

def gym_trainers_page(request):
    return render(request, "gym/trainers.html")

def gym_verification_page(request):
    return render(request, "gym/verification.html")

def gym_membership_page(request):
    return render(request, "gym/membership.html")

def gym_chat_list_page(request):
    return render(request, "gym/chat_list.html")

def gym_chat_window_page(request, id=None):
    return render(request, "gym/chat_window.html")

def gym_feed_page(request):
    return render(request, "gym/feed.html")

def gym_notifications_page(request):
    return render(request, "gym/notifications.html")
