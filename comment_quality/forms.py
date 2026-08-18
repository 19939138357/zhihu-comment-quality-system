# comment_quality/forms.py
from django import forms
from .models import Comment, BatchPrediction

class CommentForm(forms.ModelForm):
    """评论预测表单"""
    class Meta:
        model = Comment
        fields = ['content', 'source']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': '请输入要评估的知乎评论...',
                'style': 'resize: vertical;'
            }),
            'source': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
        labels = {
            'content': '评论内容',
            'source': '评论来源',
        }
        help_texts = {
            'content': '输入评论内容，系统将自动评估其质量',
            'source': '选择评论的来源平台（可选）',
        }

class BatchPredictionForm(forms.ModelForm):
    """批量预测表单"""
    class Meta:
        model = BatchPrediction
        fields = ['name', 'csv_file']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '例如: 知乎热门评论分析2026'
            }),
            'csv_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.xlsx'
            }),
        }
        labels = {
            'name': '任务名称',
            'csv_file': '数据文件',
        }
        help_texts = {
            'csv_file': '请上传包含评论内容的数据文件（支持CSV和XLSX格式，必须包含content列）',
        }