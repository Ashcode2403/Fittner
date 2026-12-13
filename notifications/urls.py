from django.urls import path

from .views import (
    NotificationListView,
    NotificationDetailView,
    MarkAllNotificationsReadView,
    NotificationUnreadCountView,
)

urlpatterns = [
    path(
        '',
        NotificationListView.as_view(),
        name='notification-list'
    ),

    path(
        'mark-all-read/',
        MarkAllNotificationsReadView.as_view(),
        name='notification-mark-all-read'
    ),

    path(
        '<int:pk>/',
        NotificationDetailView.as_view(),
        name='notification-detail'
    ),

    path(
        'unread-count/',
        NotificationUnreadCountView.as_view(),
        name='notification-unread-count',
    ),
]