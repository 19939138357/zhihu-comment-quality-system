# comment_quality/models.py
from django.db import models


class Comment(models.Model):
    """存储用户提交的评论"""
    content = models.TextField(verbose_name='评论内容')
    source = models.CharField(max_length=50, verbose_name='评论来源', blank=True)
    predicted_quality = models.CharField(max_length=50, verbose_name='预测质量', blank=True)
    quality_score = models.IntegerField(verbose_name='质量分数', null=True, blank=True)
    confidence = models.FloatField(verbose_name='置信度', null=True, blank=True)
    low_quality_prob = models.FloatField(verbose_name='低质量概率', null=True, blank=True)
    high_quality_prob = models.FloatField(verbose_name='高质量概率', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '评论'
        verbose_name_plural = '评论列表'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.content[:50]}... - {self.predicted_quality}"


class BatchPrediction(models.Model):
    """批量预测任务"""
    name = models.CharField(max_length=100, verbose_name='任务名称')
    csv_file = models.FileField(upload_to='batch_predictions/', verbose_name='CSV文件')
    total_comments = models.IntegerField(default=0, verbose_name='总评论数')
    low_quality_count = models.IntegerField(default=0, verbose_name='低质量数量')
    high_quality_count = models.IntegerField(default=0, verbose_name='高质量数量')
    results_file = models.FileField(upload_to='results/', null=True, blank=True, verbose_name='结果文件')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误信息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    status = models.CharField(
        max_length=20,
        default='pending',
        choices=[
            ('pending', '待处理'),
            ('processing', '处理中'),
            ('completed', '已完成'),
            ('failed', '失败')
        ],
        verbose_name='状态'
    )

    class Meta:
        verbose_name = '批量预测'
        verbose_name_plural = '批量预测任务'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.status}"

    @property
    def high_quality_percentage(self):
        if self.total_comments == 0:
            return 0
        return self.high_quality_count / self.total_comments * 100

    @property
    def low_quality_percentage(self):
        if self.total_comments == 0:
            return 0
        return self.low_quality_count / self.total_comments * 100


class ModelPerformance(models.Model):
    """存储模型性能指标"""
    model_name = models.CharField(max_length=100, verbose_name='模型名称')
    method_used = models.CharField(max_length=100, verbose_name='分类方法')
    accuracy = models.FloatField(verbose_name='准确率')
    f1_weighted = models.FloatField(verbose_name='加权F1')
    f1_macro = models.FloatField(verbose_name='宏平均F1')
    confusion_matrix = models.TextField(verbose_name='混淆矩阵')
    training_date = models.DateTimeField(auto_now_add=True, verbose_name='训练日期')

    class Meta:
        verbose_name = '模型性能'
        verbose_name_plural = '模型性能记录'

    def __str__(self):
        return f"{self.model_name} - 准确率: {self.accuracy:.4f}"