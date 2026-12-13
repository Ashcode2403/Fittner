from django.conf import settings
from django.db import models


class Post(models.Model):

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feed_posts'
    )

    content = models.TextField(
        blank=True
    )

    image = models.ImageField(
        upload_to='feed/posts/',
        blank=True,
        null=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f'Post #{self.id} - {self.author.email}'


class PostLike(models.Model):

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='likes'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feed_likes'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['post', 'user'],
                name='unique_post_like'
            )
        ]

    def __str__(self):
        return f'{self.user.email} liked Post #{self.post.id}'


class PostComment(models.Model):

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feed_comments'
    )

    content = models.TextField()

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f'Comment #{self.id} - Post #{self.post.id}'


class Report(models.Model):

    class TargetType(models.TextChoices):
        POST = 'POST', 'Post'
        COMMENT = 'COMMENT', 'Comment'

    class Reason(models.TextChoices):
        SPAM = 'SPAM', 'Spam'
        HARASSMENT = 'HARASSMENT', 'Harassment'
        INAPPROPRIATE = 'INAPPROPRIATE', 'Inappropriate content'
        FALSE_INFORMATION = 'FALSE_INFORMATION', 'False information'
        OTHER = 'OTHER', 'Other'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feed_reports',
    )

    target_type = models.CharField(
        max_length=20,
        choices=TargetType.choices,
    )

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='reports',
        null=True,
        blank=True,
    )

    comment = models.ForeignKey(
        PostComment,
        on_delete=models.CASCADE,
        related_name='reports',
        null=True,
        blank=True,
    )

    reason = models.CharField(
        max_length=30,
        choices=Reason.choices,
    )

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reporter.email} - {self.target_type}'