from django.urls import path

from .views import (
    PostListCreateView,
    PostDetailView,
    PostLikeView,
    PostCommentListCreateView,
    PostCommentDetailView,
    ReportCreateView,
)


urlpatterns = [
    path(
        'posts/',
        PostListCreateView.as_view(),
        name='post-list-create'
    ),

    path(
        'posts/<int:pk>/',
        PostDetailView.as_view(),
        name='post-detail'
    ),

    path(
        'posts/<int:pk>/like/',
        PostLikeView.as_view(),
        name='post-like'
    ),

    path(
        'posts/<int:post_id>/comments/',
        PostCommentListCreateView.as_view(),
        name='post-comment-list-create'
    ),

    path(
        'comments/<int:pk>/',
        PostCommentDetailView.as_view(),
        name='post-comment-detail'
    ),
    path(
    'reports/',
    ReportCreateView.as_view(),
    name='report-create',
    ),
]