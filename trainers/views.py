from django.db.models import F, Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsTrainer

from .models import (
    TrainerProfile,
    TrainerEducation,
    TrainerExperience,
    TrainerCertification,
    TrainerLanguage,
    TrainerSpecialization,
    TrainerService,
    TrainerAvailability,
)

from .serializers import (
    TrainerDetailSerializer,
    TrainerProfileSerializer,
    TrainerEducationSerializer,
    TrainerExperienceSerializer,
    TrainerCertificationSerializer,
    TrainerLanguageSerializer,
    TrainerSpecializationSerializer,
    TrainerServiceSerializer,
    TrainerAvailabilitySerializer,
    TrainerDiscoverySerializer,
)


class TrainerProfileView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TrainerProfileSerializer
    permission_classes = [IsTrainer]

    def get_object(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )
        return profile


class TrainerEducationListCreateView(generics.ListCreateAPIView):
    serializer_class = TrainerEducationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerEducation.objects.filter(
            trainer=profile
        ).order_by('-created_at')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerEducationDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerEducationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerEducation.objects.filter(
            trainer=profile
        )


class TrainerExperienceListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerExperienceSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerExperience.objects.filter(
            trainer=profile
        ).order_by('-start_date')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerExperienceDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerExperienceSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerExperience.objects.filter(
            trainer=profile
        )


class TrainerCertificationListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerCertificationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerCertification.objects.filter(
            trainer=profile
        ).order_by('-created_at')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerCertificationDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerCertificationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerCertification.objects.filter(
            trainer=profile
        )

class TrainerLanguageListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerLanguageSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerLanguage.objects.filter(
            trainer=profile
        ).order_by('language')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerLanguageDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerLanguageSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerLanguage.objects.filter(
            trainer=profile
        )

class TrainerSpecializationListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerSpecializationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerSpecialization.objects.filter(
            trainer=profile
        ).order_by('name')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerSpecializationDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerSpecializationSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerSpecialization.objects.filter(
            trainer=profile
        )

class TrainerServiceListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerServiceSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerService.objects.filter(
            trainer=profile
        ).order_by('-created_at')

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)

class TrainerServiceDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerServiceSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerService.objects.filter(
            trainer=profile
        )

class TrainerAvailabilityListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = TrainerAvailabilitySerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerAvailability.objects.filter(
            trainer=profile
        ).order_by(
            'day_of_week',
            'start_time',
        )

    def perform_create(self, serializer):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        serializer.save(trainer=profile)


class TrainerAvailabilityDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = TrainerAvailabilitySerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        profile, created = TrainerProfile.objects.get_or_create(
            user=self.request.user
        )

        return TrainerAvailability.objects.filter(
            trainer=profile
        )

class TrainerDiscoveryListView(generics.ListAPIView):
    serializer_class = TrainerDiscoverySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = TrainerProfile.objects.filter(
            user__is_active=True
        ).select_related(
            'user'
        ).prefetch_related(
            'specializations',
            'services',
            'availabilities',
        )

        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        location = self.request.query_params.get('location')
        specialization = self.request.query_params.get('specialization')
        verified = self.request.query_params.get('verified')
        min_experience = self.request.query_params.get('min_experience')
        max_experience = self.request.query_params.get('max_experience')
        min_fee = self.request.query_params.get('min_fee')
        max_fee = self.request.query_params.get('max_fee')
        available_day = self.request.query_params.get('available_day')
        has_availability = self.request.query_params.get('has_availability')
        ordering = self.request.query_params.get('ordering')

        if search:
            search_term = search.strip()
            queryset = queryset.filter(
                Q(user__first_name__icontains=search_term) |
                Q(user__last_name__icontains=search_term) |
                Q(user__username__icontains=search_term) |
                Q(user__email__icontains=search_term) |
                Q(bio__icontains=search_term) |
                Q(location__icontains=search_term) |
                Q(specializations__name__icontains=search_term) |
                Q(services__name__icontains=search_term)
            )

        if location:
            queryset = queryset.filter(
                location__icontains=location.strip()
            )

        if specialization:
            queryset = queryset.filter(
                specializations__name__icontains=specialization.strip()
            )

        if verified is not None:
            if verified.lower() == 'true':
                queryset = queryset.filter(is_verified=True)
            elif verified.lower() == 'false':
                queryset = queryset.filter(is_verified=False)

        if min_experience:
            try:
                queryset = queryset.filter(
                    years_of_experience__gte=int(min_experience)
                )
            except (ValueError, TypeError):
                pass

        if max_experience:
            try:
                queryset = queryset.filter(
                    years_of_experience__lte=int(max_experience)
                )
            except (ValueError, TypeError):
                pass

        if min_fee:
            try:
                queryset = queryset.filter(
                    consultation_fee__gte=min_fee
                )
            except (ValueError, TypeError):
                pass

        if max_fee:
            try:
                queryset = queryset.filter(
                    consultation_fee__lte=max_fee
                )
            except (ValueError, TypeError):
                pass

        if available_day is not None and str(available_day).strip() != '':
            try:
                queryset = queryset.filter(
                    availabilities__day_of_week=int(available_day),
                    availabilities__is_available=True
                )
            except (ValueError, TypeError):
                pass

        if has_availability and has_availability.lower() == 'true':
            queryset = queryset.filter(
                availabilities__is_available=True
            )

        queryset = queryset.distinct()

        valid_orderings = {
            'experience_desc': F('years_of_experience').desc(nulls_last=True),
            'experience_asc': F('years_of_experience').asc(nulls_last=True),
            'fee_asc': F('consultation_fee').asc(nulls_last=True),
            'fee_desc': F('consultation_fee').desc(nulls_last=True),
            'name_asc': 'user__first_name',
            'newest': '-created_at',
        }
        if ordering and ordering in valid_orderings:
            queryset = queryset.order_by(valid_orderings[ordering], '-is_verified', '-id')
        else:
            queryset = queryset.order_by('-is_verified', '-created_at', '-id')

        return queryset

class TrainerDiscoveryDetailView(generics.RetrieveAPIView):
    serializer_class = TrainerDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return TrainerProfile.objects.filter(
            user__is_active=True
        ).select_related(
            'user'
        ).prefetch_related(
            'services',
            'specializations',
            'educations',
            'experiences',
            'languages',
            'certifications',
            'availabilities',
        )


# ── HTML page views ───────────────────────────────────────────────────────────
from django.shortcuts import render


def trainer_edit_profile_page(request):
    return render(request, 'trainer/edit_profile.html')

def trainer_profile_setup_page(request):
    return render(request, 'trainer/profile_setup.html')

def trainer_public_profile_page(request):
    return render(request, 'trainer/public_profile.html')

def trainer_pricing_page(request):
    return render(request, 'trainer/pricing.html')

def trainer_availability_page(request):
    return render(request, 'trainer/availability.html')

def trainer_bookings_page(request):
    return render(request, 'trainer/bookings.html')

def trainer_booking_detail_page(request, id):
    return render(request, 'trainer/booking_detail.html')

def trainer_earnings_page(request):
    return render(request, 'trainer/earnings.html')

def trainer_payments_page(request):
    return render(request, 'trainer/payments.html')

def trainer_invoices_page(request):
    return render(request, 'trainer/invoices.html')

def trainer_membership_page(request):
    return render(request, 'trainer/membership.html')

def trainer_chat_list_page(request):
    return render(request, 'trainer/chat_list.html')

def trainer_chat_window_page(request, id):
    return render(request, 'trainer/chat_window.html')

def trainer_feed_page(request):
    return render(request, 'trainer/feed.html')

def trainer_my_posts_page(request):
    return render(request, 'trainer/my_posts.html')

def trainer_verification_page(request):
    return render(request, 'trainer/verification.html')

def trainer_notifications_page(request):
    return render(request, 'trainer/notifications.html')
