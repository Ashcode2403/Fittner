from django.urls import path

from .views import (
    MembershipPlanListView,
    MembershipListView,
    MembershipDetailView,
)


urlpatterns = [
    path(
        'plans/',
        MembershipPlanListView.as_view(),
        name='membership-plan-list'
    ),

    path(
        '',
        MembershipListView.as_view(),
        name='membership-list'
    ),

    path(
        '<int:pk>/',
        MembershipDetailView.as_view(),
        name='membership-detail'
    ),
]