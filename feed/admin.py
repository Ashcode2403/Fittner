from django.contrib import admin

from .models import Post, PostLike, PostComment, Report


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'author',
        'content_preview',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'created_at',
    )

    search_fields = (
        'author__email',
        'content',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    def content_preview(self, obj):
        return obj.content[:50]

    content_preview.short_description = 'Content'


@admin.register(PostLike)
class PostLikeAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'post',
        'user',
        'created_at',
    )

    search_fields = (
        'user__email',
    )


@admin.register(PostComment)
class PostCommentAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'post',
        'user',
        'content_preview',
        'created_at',
    )

    search_fields = (
        'user__email',
        'content',
    )

    def content_preview(self, obj):
        return obj.content[:50]

    content_preview.short_description = 'Comment'


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'reporter',
        'target_type',
        'post',
        'comment',
        'reason',
        'created_at',
    )

    list_filter = (
        'target_type',
        'reason',
        'created_at',
    )

    search_fields = (
        'reporter__email',
        'description',
    )

    readonly_fields = (
        'reporter',
        'target_type',
        'post',
        'comment',
        'reason',
        'description',
        'created_at',
    )

    ordering = ('-created_at',)