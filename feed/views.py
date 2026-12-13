from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Post, PostLike, PostComment, Report
from .serializers import (
    PostSerializer,
    PostCommentSerializer,
    ReportSerializer,
)


class PostListCreateView(generics.ListCreateAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = (
            Post.objects
            .filter(is_active=True)
            .select_related('author')
            .order_by('-created_at')
        )
        author_id = self.request.query_params.get('author')
        if author_id:
            qs = qs.filter(author_id=author_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(
            author=self.request.user
        )


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Post.objects.filter(
            is_active=True
        ).select_related('author')

    def perform_update(self, serializer):
        post = self.get_object()

        if post.author != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only edit your own posts.'
            )

        serializer.save()

    def perform_destroy(self, instance):
        if instance.author != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only delete your own posts.'
            )

        instance.delete()


class PostLikeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = Post.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not post:
            return Response(
                {'detail': 'Post not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        like, created = PostLike.objects.get_or_create(
            post=post,
            user=request.user
        )

        if not created:
            return Response(
                {'message': 'You already liked this post.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {'message': 'Post liked successfully.'},
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):
        deleted, _ = PostLike.objects.filter(
            post_id=pk,
            user=request.user
        ).delete()

        if not deleted:
            return Response(
                {'detail': 'Like not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {'message': 'Post unliked successfully.'},
            status=status.HTTP_200_OK
        )


class PostCommentListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = PostCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            PostComment.objects
                .filter(
                    post_id=self.kwargs['post_id'],
                    post__is_active=True,
                    is_active=True,
                )
            .select_related('user')
            .order_by('created_at')
        )

    def perform_create(self, serializer):
        post = Post.objects.filter(
            id=self.kwargs['post_id'],
            is_active=True
        ).first()

        if not post:
            from rest_framework.exceptions import NotFound

            raise NotFound('Post not found.')

        serializer.save(
            post=post,
            user=self.request.user
        )


class PostCommentDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = PostCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PostComment.objects.filter(
            post__is_active=True,
            is_active=True,
        ).select_related('user')

    def perform_update(self, serializer):
        comment = self.get_object()

        if comment.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only edit your own comments.'
            )

        serializer.save()

    def perform_destroy(self, instance):
        if instance.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                'You can only delete your own comments.'
            )

        instance.delete()

class ReportCreateView(generics.CreateAPIView):
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(
            reporter=self.request.user
        )