from django.urls import path

from .views import (
    TrainerDiscoveryListView,
    TrainerProfileView,
    TrainerEducationListCreateView,
    TrainerEducationDetailView,
    TrainerExperienceListCreateView,
    TrainerExperienceDetailView,
    TrainerCertificationListCreateView,
    TrainerCertificationDetailView,
    TrainerLanguageListCreateView,
    TrainerLanguageDetailView,
    TrainerSpecializationListCreateView,
    TrainerSpecializationDetailView,
    TrainerServiceListCreateView,
    TrainerServiceDetailView,
    TrainerAvailabilityListCreateView,
    TrainerAvailabilityDetailView,
    TrainerDiscoveryDetailView,
)

urlpatterns = [
    path(
        'profile/',
        TrainerProfileView.as_view(),
        name='trainer-profile',
    ),

    path(
        'education/',
        TrainerEducationListCreateView.as_view(),
        name='trainer-education-list-create',
    ),

    path(
        'education/<int:pk>/',
        TrainerEducationDetailView.as_view(),
        name='trainer-education-detail',
    ),

    path(
        'experience/',
        TrainerExperienceListCreateView.as_view(),
        name='trainer-experience-list-create',
    ),

    path(
        'experience/<int:pk>/',
        TrainerExperienceDetailView.as_view(),
        name='trainer-experience-detail',
    ),

    path(
        'certifications/',
        TrainerCertificationListCreateView.as_view(),
        name='trainer-certification-list-create',
    ),

    path(
        'certifications/<int:pk>/',
        TrainerCertificationDetailView.as_view(),
        name='trainer-certification-detail',
    ),

    path(
        'languages/',
        TrainerLanguageListCreateView.as_view(),
        name='trainer-language-list-create',
    ),

    path(
        'languages/<int:pk>/',
        TrainerLanguageDetailView.as_view(),
        name='trainer-language-detail',
    ),

    path(
        'specializations/',
        TrainerSpecializationListCreateView.as_view(),
        name='trainer-specialization-list-create',
    ),

    path(
        'specializations/<int:pk>/',
        TrainerSpecializationDetailView.as_view(),
        name='trainer-specialization-detail',
    ),

    path(
    'services/',
    TrainerServiceListCreateView.as_view(),
    name='trainer-service-list-create',
    ),

    path(
        'services/<int:pk>/',
        TrainerServiceDetailView.as_view(),
        name='trainer-service-detail',
    ),

    path(
    'availability/',
    TrainerAvailabilityListCreateView.as_view(),
    name='trainer-availability-list-create',
    ),

    path(
        'availability/<int:pk>/',
        TrainerAvailabilityDetailView.as_view(),
        name='trainer-availability-detail',
    ),

    path(
    '',
    TrainerDiscoveryListView.as_view(),
    name='trainer-discovery-list'
    ),

    path(
        'discover/<int:pk>/',
        TrainerDiscoveryDetailView.as_view(),
        name='trainer-discovery-detail'
    ),
]