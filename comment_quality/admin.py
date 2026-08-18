# comment_quality/admin.py
from django.contrib import admin
from .models import Comment, BatchPrediction, ModelPerformance


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('content_preview', 'predicted_quality', 'confidence', 'created_at')
    list_filter = ('predicted_quality', 'created_at')
    search_fields = ('content',)
    readonly_fields = ('created_at',)

    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content

    content_preview.short_description = '内容预览'


@admin.register(BatchPrediction)
class BatchPredictionAdmin(admin.ModelAdmin):
    list_display = ('name', 'total_comments', 'low_quality_count', 'high_quality_count', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    readonly_fields = ('created_at', 'completed_at', 'total_comments', 'low_quality_count', 'high_quality_count')

    def has_add_permission(self, request):
        return False  # 不允许在admin中添加，只能通过前台添加


@admin.register(ModelPerformance)
class ModelPerformanceAdmin(admin.ModelAdmin):
    list_display = ('model_name', 'method_used', 'accuracy', 'f1_weighted', 'training_date')
    readonly_fields = ('training_date',)