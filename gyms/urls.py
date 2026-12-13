from django.urls import path

from .views import (
    GymListCreateView,
    GymDetailView,
    GymTrainerListCreateView,
    GymTrainerDetailView,
)


urlpatterns = [
    path(
        '',
        GymListCreateView.as_view(),
        name='gym-list-create'
    ),

    path(
        '<int:pk>/',
        GymDetailView.as_view(),
        name='gym-detail'
    ),

    path(
        '<int:gym_id>/trainers/',
        GymTrainerListCreateView.as_view(),
        name='gym-trainer-list-create'
    ),

    path(
        'trainers/<int:pk>/',
        GymTrainerDetailView.as_view(),
        name='gym-trainer-detail'
    ),
]