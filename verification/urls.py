from django.urls import path

from .views import (
    InitiateVerificationPaymentView,
    VerificationRequestDetailView,
    VerificationRequestListView,
)


urlpatterns = [
    # List paid/submitted verification requests (existing)
    path(
        '',
        VerificationRequestListView.as_view(),
        name='verification-list'
    ),

    # Retrieve a specific request (existing)
    path(
        '<int:pk>/',
        VerificationRequestDetailView.as_view(),
        name='verification-detail'
    ),

    # NEW: initiate payment for verification application fee
    path(
        'initiate-payment/',
        InitiateVerificationPaymentView.as_view(),
        name='verification-initiate-payment'
    ),
]
