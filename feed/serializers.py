from rest_framework import serializers
from django.core.exceptions import ObjectDoesNotExist

from .models import Post, PostComment, Report


class PostCommentSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    user_email = serializers.EmailField(
        source='user.email',
        read_only=True,
    )

    class Meta:
        model = PostComment
        fields = [
            'id',
            'post',
            'user',
            'user_name',
            'user_email',
            'content',
            'is_active',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'post',
            'user',
            'user_name',
            'user_email',
            'is_active',
            'created_at',
            'updated_at',
        ]

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.email


class PostSerializer(serializers.ModelSerializer):

    author_name = serializers.SerializerMethodField()

    author_email = serializers.EmailField(
        source='author.email',
        read_only=True
    )

    author_role = serializers.CharField(
        source='author.role',
        read_only=True
    )

    author_trainer_id = serializers.SerializerMethodField()

    author_photo = serializers.SerializerMethodField()

    likes_count = serializers.IntegerField(
        source='likes.count',
        read_only=True
    )

    comments_count = serializers.IntegerField(
        source='comments.count',
        read_only=True
    )

    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Post

        fields = [
            'id',
            'author',
            'author_name',
            'author_email',
            'author_role',
            'author_trainer_id',
            'author_photo',
            'content',
            'image',
            'likes_count',
            'comments_count',
            'is_liked',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'author',
            'author_name',
            'author_email',
            'author_role',
            'author_trainer_id',
            'author_photo',
            'likes_count',
            'comments_count',
            'is_liked',
            'created_at',
            'updated_at',
        ]

    def get_author_name(self, obj):
        return obj.author.get_full_name() or obj.author.email

    def get_author_trainer_id(self, obj):
        if obj.author.role != 'TRAINER':
            return None
        try:
            return obj.author.trainer_profile.id
        except ObjectDoesNotExist:
            return None

    def get_is_liked(self, obj):
        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            return False

        return obj.likes.filter(
            user=request.user
        ).exists()

    def get_author_photo(self, obj):
        """Return the author's profile photo URL if available."""
        request = self.context.get('request')
        author = obj.author
        # Try trainer profile photo
        if hasattr(author, 'trainer_profile') and author.trainer_profile.profile_photo:
            photo = author.trainer_profile.profile_photo
            if request:
                return request.build_absolute_uri(photo.url)
            return photo.url
        # Try gym profile photo
        if hasattr(author, 'gym_profile') and author.gym_profile.profile_photo:
            photo = author.gym_profile.profile_photo
            if request:
                return request.build_absolute_uri(photo.url)
            return photo.url
        return None

class ReportSerializer(serializers.ModelSerializer):

    class Meta:
        model = Report
        fields = [
            'id',
            'target_type',
            'post',
            'comment',
            'reason',
            'description',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]

    def validate(self, attrs):
        target_type = attrs.get('target_type')
        post = attrs.get('post')
        comment = attrs.get('comment')

        if target_type == Report.TargetType.POST:
            if not post:
                raise serializers.ValidationError({
                    'post': 'Post is required for a post report.'
                })

            if comment:
                raise serializers.ValidationError({
                    'comment': 'Comment must be empty when reporting a post.'
                })

            if not post.is_active:
                raise serializers.ValidationError({
                    'post': 'This post is no longer available.'
                })

        elif target_type == Report.TargetType.COMMENT:
            if not comment:
                raise serializers.ValidationError({
                    'comment': 'Comment is required for a comment report.'
                })

            if post:
                raise serializers.ValidationError({
                    'post': 'Post must be empty when reporting a comment.'
                })

        else:
            raise serializers.ValidationError({
                'target_type': 'Invalid report target.'
            })

        request = self.context.get('request')

        if request and request.user.is_authenticated:
            existing_report = Report.objects.filter(
                reporter=request.user,
                target_type=target_type,
                post=post,
                comment=comment,
            ).exists()

            if existing_report:
                raise serializers.ValidationError({
                    'detail': 'You have already reported this content.'
                })

        return attrs

    def create(self, validated_data):
        request = self.context['request']

        return Report.objects.create(
            reporter=request.user,
            **validated_data,
        )