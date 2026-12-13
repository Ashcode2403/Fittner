from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from trainers.models import TrainerProfile
from feed.serializers import PostCommentSerializer
from .models import Post, PostLike, PostComment, Report


class FeedTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.other_user = User.objects.create_user(
            email='other@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.post = Post.objects.create(
            author=self.user,
            content='My first fitness post',
            is_active=True,
        )

        self.client.force_authenticate(
            user=self.user
        )


    def test_user_can_view_active_posts(self):
        url = reverse('post-list-create')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

        self.assertEqual(
            response.data[0]['id'],
            self.post.id,
        )

    def test_client_can_publish_community_post(self):
        response = self.client.post(
            reverse('post-list-create'),
            {'content': 'Sharing my first community update.'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['author_name'], 'Test Client')
        self.assertTrue(
            Post.objects.filter(
                author=self.user,
                content='Sharing my first community update.',
            ).exists()
        )

    def test_trainer_post_includes_trainer_profile_id(self):
        trainer = User.objects.create_user(
            email='trainer@test.com',
            password='StrongPassword123!',
            role=User.Role.TRAINER,
        )
        profile = TrainerProfile.objects.create(user=trainer)
        post = Post.objects.create(author=trainer, content='Trainer update')

        response = self.client.get(reverse('post-list-create'))
        trainer_post = next(item for item in response.data if item['id'] == post.id)

        self.assertEqual(trainer_post['author_trainer_id'], profile.id)

    def test_inactive_post_is_not_visible(self):
        self.post.is_active = False
        self.post.save()

        url = reverse('post-list-create')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            0,
        )

    def test_user_can_like_post(self):
        url = reverse(
            'post-like',
            kwargs={'pk': self.post.id},
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            PostLike.objects.filter(
                post=self.post,
                user=self.user,
            ).exists()
        )

    def test_user_can_unlike_post(self):
        PostLike.objects.create(
            post=self.post,
            user=self.user,
        )

        url = reverse(
            'post-like',
            kwargs={'pk': self.post.id},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            PostLike.objects.filter(
                post=self.post,
                user=self.user,
            ).exists()
        )

    def test_user_can_create_comment(self):
        url = reverse(
            'post-comment-list-create',
            kwargs={'post_id': self.post.id},
        )

        response = self.client.post(
            url,
            {
                'content': 'Great post!',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            PostComment.objects.filter(
                post=self.post,
                user=self.user,
                content='Great post!',
            ).exists()
        )

    def test_inactive_comment_is_not_visible(self):
        comment = PostComment.objects.create(
            post=self.post,
            user=self.user,
            content='Hidden comment',
            is_active=False,
        )

        url = reverse(
            'post-comment-list-create',
            kwargs={'post_id': self.post.id},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            any(
                item['id'] == comment.id
                for item in response.data
            )
        )

    def test_user_can_edit_own_comment(self):
        comment = PostComment.objects.create(
            post=self.post,
            user=self.user,
            content='Original comment',
        )

        url = reverse(
            'post-comment-detail',
            kwargs={'pk': comment.id},
        )

        response = self.client.patch(
            url,
            {
                'content': 'Updated comment',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        comment.refresh_from_db()

        self.assertEqual(
            comment.content,
            'Updated comment',
        )

    def test_user_can_report_post(self):
        url = reverse('report-create')

        response = self.client.post(
            url,
            {
                'target_type': 'POST',
                'post': self.post.id,
                'reason': 'SPAM',
                'description': 'This post appears to be spam.',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            Report.objects.filter(
                reporter=self.user,
                post=self.post,
            ).exists()
        )

    def test_duplicate_post_report_rejected(self):
        Report.objects.create(
            reporter=self.user,
            target_type=Report.TargetType.POST,
            post=self.post,
            reason=Report.Reason.SPAM,
            description='First report',
        )

        url = reverse('report-create')

        response = self.client.post(
            url,
            {
                'target_type': 'POST',
                'post': self.post.id,
                'reason': 'SPAM',
                'description': 'Second report',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Report.objects.filter(
                reporter=self.user,
                post=self.post,
            ).count(),
            1,
        )