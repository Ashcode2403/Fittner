from django.urls import path

from .views import (
    BookingAvailabilityView,
    BookingCancelView,
    BookingCancelView,
    BookingListCreateView,
    BookingDetailView,
    TrainerBookingListView,
    TrainerBookingDetailView,
)


urlpatterns = [
    # Client
    path(
        '',
        BookingListCreateView.as_view(),
        name='booking-list-create',
    ),
    path('availability/', BookingAvailabilityView.as_view(), name='booking-availability'),

    path(
        '<int:pk>/',
        BookingDetailView.as_view(),
        name='booking-detail',
    ),

    # Trainer
    path(
        'trainer/',
        TrainerBookingListView.as_view(),
        name='trainer-booking-list',
    ),

    path(
        'trainer/<int:pk>/',
        TrainerBookingDetailView.as_view(),
        name='trainer-booking-detail',
    ),

    path(
    '<int:pk>/cancel/',
    BookingCancelView.as_view(),
    name='booking-cancel'
    ),

    
]