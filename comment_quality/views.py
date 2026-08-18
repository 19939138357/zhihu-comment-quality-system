# comment_quality/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import TemplateView, ListView, DetailView
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
import json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.offline import plot
import io
import csv
import os

from zhihu_quality_system import settings
from .forms import CommentForm, BatchPredictionForm
from .models import Comment, BatchPrediction, ModelPerformance
from .ml_model import ModelLoader


class IndexView(TemplateView):
    """首页"""
    template_name = 'comment_quality/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 获取模型信息
        model_loader = ModelLoader()
        model_info = model_loader.get_model_info()

        # 获取统计数据
        total_comments = Comment.objects.count()
        low_quality = Comment.objects.filter(predicted_quality='低质量').count()
        high_quality = Comment.objects.filter(predicted_quality='高质量').count()

        context.update({
            'model_info': model_info,
            'total_comments': total_comments,
            'low_quality': low_quality,
            'high_quality': high_quality,
            'form': CommentForm(),
        })

        return context


class PredictView(TemplateView):
    """单条评论预测"""
    template_name = 'comment_quality/predict.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {
            'form': CommentForm(),
            'recent_predictions': Comment.objects.all()[:10]
        })

    def post(self, request, *args, **kwargs):
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)

            # 使用模型进行预测
            model_loader = ModelLoader()
            prediction_result = model_loader.predict(comment.content)

            # 保存预测结果
            if 'error' not in prediction_result:
                comment.predicted_quality = prediction_result['predicted_quality']
                comment.quality_score = prediction_result['quality_score']
                comment.confidence = prediction_result['confidence']
                comment.low_quality_prob = prediction_result['probabilities']['低质量']
                comment.high_quality_prob = prediction_result['probabilities']['高质量']
                comment.save()

                messages.success(request, '预测完成！')
                return render(request, self.template_name, {
                    'form': CommentForm(),
                    'prediction_result': prediction_result,
                    'comment': comment,
                    'recent_predictions': Comment.objects.all()[:10]
                })
            else:
                messages.error(request, f"预测失败: {prediction_result['error']}")

        return render(request, self.template_name, {
            'form': form,
            'recent_predictions': Comment.objects.all()[:10]
        })


class BatchPredictView(TemplateView):
    """批量预测"""
    template_name = 'comment_quality/batch_predict.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {
            'form': BatchPredictionForm(),
            'recent_tasks': BatchPrediction.objects.all()[:5]
        })

    def post(self, request, *args, **kwargs):
        form = BatchPredictionForm(request.POST, request.FILES)
        if form.is_valid():
            batch_task = form.save(commit=False)
            batch_task.status = 'pending'
            batch_task.save()

            # 异步处理批量预测（这里简化处理，实际应使用Celery等异步任务队列）
            self._process_batch_prediction(batch_task)

            messages.success(request, '批量预测任务已提交！')
            return redirect('comment_quality:batch_predict_results', pk=batch_task.pk)

        return render(request, self.template_name, {
            'form': form,
            'recent_tasks': BatchPrediction.objects.all()[:5]
        })

    def _process_batch_prediction(self, batch_task):
        """处理批量预测（支持最多10万条）"""
        try:
            batch_task.status = 'processing'
            batch_task.save()

            file_path = batch_task.csv_file.path
            file_extension = file_path.split('.')[-1].lower()
            
            if file_extension == 'csv':
                df = pd.read_csv(file_path)
            elif file_extension == 'xlsx':
                df = pd.read_excel(file_path)
            else:
                raise ValueError("不支持的文件格式，仅支持CSV和XLSX文件")

            if 'content' not in df.columns:
                raise ValueError("文件必须包含'content'列")

            if len(df) > 100000:
                df = df.head(100000)

            model_loader = ModelLoader()

            predictions = []
            contents = df['content'].fillna('').astype(str).tolist()

            batch_size = 200
            for i in range(0, len(contents), batch_size):
                batch_contents = contents[i:i + batch_size]
                batch_results = model_loader.batch_predict(batch_contents)
                predictions.extend(batch_results)

            # 添加预测结果到DataFrame
            df['predicted_quality'] = [p['predicted_quality'] for p in predictions]
            df['quality_score'] = [p['quality_score'] for p in predictions]
            df['confidence'] = [p['confidence'] for p in predictions]
            df['low_quality_prob'] = [p['probabilities']['低质量'] for p in predictions]
            df['high_quality_prob'] = [p['probabilities']['高质量'] for p in predictions]

            # 统计信息
            batch_task.total_comments = len(df)
            batch_task.low_quality_count = (df['predicted_quality'] == '低质量').sum()
            batch_task.high_quality_count = (df['predicted_quality'] == '高质量').sum()

            # 保存结果到CSV
            timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
            result_filename = f"batch_results_{batch_task.id}_{timestamp}.csv"

            # 保存到media目录
            import os
            result_path = os.path.join('results', result_filename)
            full_path = os.path.join(settings.MEDIA_ROOT, result_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            df.to_csv(full_path, index=False, encoding='utf-8-sig')
            batch_task.results_file.name = result_path

            batch_task.status = 'completed'
            batch_task.completed_at = timezone.now()
            batch_task.save()

        except Exception as e:
            batch_task.status = 'failed'
            batch_task.error_message = str(e)
            batch_task.save()
            print(f"批量预测失败: {e}")


@method_decorator(login_required, name='dispatch')
class BatchPredictResultsView(DetailView):
    """批量预测结果"""
    model = BatchPrediction
    template_name = 'comment_quality/results.html'
    context_object_name = 'batch_task'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        batch_task = self.object

        if batch_task.results_file:
            try:
                results_df = pd.read_csv(batch_task.results_file.path)

                confidence_col = results_df['confidence'].dropna()
                context['confidence_samples'] = confidence_col.tolist()
                context['avg_confidence'] = float(confidence_col.mean()) if len(confidence_col) > 0 else 0
                context['max_confidence'] = float(confidence_col.max()) if len(confidence_col) > 0 else 0
                context['min_confidence'] = float(confidence_col.min()) if len(confidence_col) > 0 else 0

                context['sample_data'] = results_df.head(20).to_dict('records')

            except Exception as e:
                print(f"读取结果文件失败: {e}")
                context['error'] = str(e)
                context['confidence_samples'] = []
                context['avg_confidence'] = 0
                context['max_confidence'] = 0
                context['min_confidence'] = 0
                context['sample_data'] = []
        else:
            context['confidence_samples'] = []
            context['avg_confidence'] = 0
            context['max_confidence'] = 0
            context['min_confidence'] = 0
            context['sample_data'] = []

        return context


class AnalyzeView(TemplateView):
    """数据分析页面"""
    template_name = 'comment_quality/analyze.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 添加当前时间
        from django.utils import timezone
        context['current_time'] = timezone.now()

        # 添加模型信息
        model_loader = ModelLoader()
        context['model_info'] = model_loader.get_model_info()

        rows = []

        # 单条评估数据
        comments = Comment.objects.all()
        for c in comments:
            rows.append({
                'content': (c.content[:100] if c.content else ''),
                'quality': c.predicted_quality,
                'quality_score': c.quality_score,
                'confidence': c.confidence,
                'low_prob': c.low_quality_prob,
                'high_prob': c.high_quality_prob,
                'created_at': c.created_at,
            })

        # 批量评估数据
        batch_tasks = BatchPrediction.objects.filter(status='completed')
        for task in batch_tasks:
            if task.results_file:
                try:
                    batch_df = pd.read_csv(task.results_file.path)
                    for _, row in batch_df.iterrows():
                        rows.append({
                            'content': str(row.get('content', ''))[:100],
                            'quality': row.get('predicted_quality', ''),
                            'quality_score': row.get('quality_score', None),
                            'confidence': row.get('confidence', None),
                            'low_prob': row.get('low_quality_prob', None),
                            'high_prob': row.get('high_quality_prob', None),
                            'created_at': task.created_at,
                        })
                except Exception as e:
                    print(f"读取批量结果失败({task.name}): {e}")

        if rows:
            df = pd.DataFrame(rows)

            total = len(df)
            low_count = (df['quality'] == '低质量').sum()
            high_count = (df['quality'] == '高质量').sum()

            context['total_count'] = total
            context['low_count'] = int(low_count)
            context['high_count'] = int(high_count)
            context['low_percentage'] = (low_count / total * 100) if total > 0 else 0
            context['high_percentage'] = (high_count / total * 100) if total > 0 else 0
            context['avg_confidence'] = df['confidence'].mean()
            context['max_confidence'] = df['confidence'].max() if not df['confidence'].isna().all() else None
            context['min_confidence'] = df['confidence'].min() if not df['confidence'].isna().all() else None

            # 质量分布图
            fig_dist = px.pie(
                names=['低质量', '高质量'],
                values=[int(low_count), int(high_count)],
                title='评论质量分布',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            fig_dist.update_layout(
                font=dict(
                    family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                )
            )
            context['distribution_chart'] = plot(fig_dist, output_type='div')

            # 置信度箱线图
            conf_df = df.dropna(subset=['confidence'])
            if not conf_df.empty:
                fig_box = px.box(
                    conf_df,
                    x='quality',
                    y='confidence',
                    title='置信度分布',
                    color='quality',
                    color_discrete_map={'低质量': '#FF6B6B', '高质量': '#4ECDC4'}
                )
                fig_box.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    )
                )
                context['box_chart'] = plot(fig_box, output_type='div')

            # 最近评估趋势（取最近50条有时间的记录）
            dated_df = df.dropna(subset=['created_at']).sort_values('created_at', ascending=False).head(50)
            if not dated_df.empty:
                recent_data = []
                for _, r in dated_df.iterrows():
                    recent_data.append({
                        'date': r['created_at'].strftime('%m-%d %H:%M') if hasattr(r['created_at'], 'strftime') else str(r['created_at']),
                        'quality': 1 if r['quality'] == '高质量' else 0,
                        'confidence': r['confidence']
                    })
                recent_df = pd.DataFrame(recent_data)
                fig_trend = px.line(
                    recent_df,
                    x='date',
                    y='quality',
                    title='最近评估趋势',
                    markers=True
                )
                fig_trend.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    )
                )
                fig_trend.update_yaxes(title_text='质量 (0=低, 1=高)')
                context['trend_chart'] = plot(fig_trend, output_type='div')

            # 置信度分布直方图
            conf_df = df.dropna(subset=['confidence'])
            if not conf_df.empty:
                fig_confidence = px.histogram(
                    conf_df,
                    x='confidence',
                    nbins=20,
                    title='置信度分布直方图',
                    color='quality',
                    color_discrete_map={'低质量': '#FF6B6B', '高质量': '#4ECDC4'},
                    marginal='box'
                )
                fig_confidence.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    ),
                    xaxis_title='置信度',
                    yaxis_title='评论数量'
                )
                context['confidence_chart'] = plot(fig_confidence, output_type='div')

            # 质量评分分布
            score_df = df.dropna(subset=['quality_score'])
            if not score_df.empty:
                fig_score = px.histogram(
                    score_df,
                    x='quality_score',
                    nbins=10,
                    title='质量评分分布',
                    color='quality',
                    color_discrete_map={'低质量': '#FF6B6B', '高质量': '#4ECDC4'}
                )
                fig_score.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    ),
                    xaxis_title='质量评分',
                    yaxis_title='评论数量'
                )
                context['score_chart'] = plot(fig_score, output_type='div')

            # 评估时间分布（按小时）
            time_df = df.dropna(subset=['created_at'])
            if not time_df.empty:
                time_df['hour'] = time_df['created_at'].apply(lambda x: x.hour if hasattr(x, 'hour') else 0)
                hour_counts = time_df.groupby('hour').size().reset_index(name='count')
                fig_time = px.bar(
                    hour_counts,
                    x='hour',
                    y='count',
                    title='评估时间分布（按小时）'
                )
                fig_time.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    ),
                    xaxis_title='小时',
                    yaxis_title='评估数量'
                )
                context['time_chart'] = plot(fig_time, output_type='div')

            # 批量任务分析
            batch_tasks = BatchPrediction.objects.all().order_by('-created_at')[:10]
            if batch_tasks:
                batch_data = []
                for task in batch_tasks:
                    batch_data.append({
                        'name': task.name[:20] + '...' if len(task.name) > 20 else task.name,
                        'total': task.total_comments or 0,
                        'high': task.high_quality_count or 0,
                        'low': task.low_quality_count or 0,
                        'status': task.get_status_display()
                    })
                batch_df = pd.DataFrame(batch_data)
                fig_batch = px.bar(
                    batch_df,
                    x='name',
                    y=['high', 'low'],
                    title='最近批量评估任务分析',
                    labels={'value': '评论数量', 'name': '任务名称'},
                    color_discrete_map={'high': '#4ECDC4', 'low': '#FF6B6B'},
                    barmode='group'
                )
                fig_batch.update_layout(
                    font=dict(
                        family="Arial, 'Microsoft YaHei', 'SimHei', sans-serif"
                    )
                )
                context['batch_chart'] = plot(fig_batch, output_type='div')
            else:
                context['batch_chart'] = None
        else:
            context['total_count'] = 0
            context['low_count'] = 0
            context['high_count'] = 0
            context['low_percentage'] = 0
            context['high_percentage'] = 0
            context['avg_confidence'] = 0
            context['max_confidence'] = 0
            context['min_confidence'] = 0
            context['distribution_chart'] = None
            context['box_chart'] = None
            context['trend_chart'] = None
            context['confidence_chart'] = None
            context['score_chart'] = None
            context['time_chart'] = None
            context['batch_chart'] = None

        return context

class AboutView(TemplateView):
    """关于页面"""
    template_name = 'comment_quality/about.html'


class DataScreenView(TemplateView):
    """数据大屏页面"""
    template_name = 'comment_quality/data_screen.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # 获取统计数据
        try:
            from django.contrib.auth.models import User
            total_users = User.objects.count()
        except:
            total_users = 0
        total_comments = Comment.objects.count()
        total_predictions = BatchPrediction.objects.count()
        
        # 质量分布
        high_quality = Comment.objects.filter(predicted_quality='高质量').count()
        low_quality = Comment.objects.filter(predicted_quality='低质量').count()
        
        # 等级分布（根据置信度）
        grade_a = Comment.objects.filter(quality_score__gte=90).count()
        grade_b = Comment.objects.filter(quality_score__gte=70, quality_score__lt=90).count()
        grade_c = Comment.objects.filter(quality_score__gte=50, quality_score__lt=70).count()
        grade_d = Comment.objects.filter(quality_score__lt=50).count()
        
        # 最近的评估记录
        recent_predictions = Comment.objects.order_by('-created_at')[:10]
        
        # 趋势数据（最近7天）
        from datetime import timedelta
        today = timezone.now().date()
        dates = [(today - timedelta(days=i)).strftime('%m/%d') for i in range(6, -1, -1)]
        counts = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = Comment.objects.filter(created_at__date=date).count()
            counts.append(count)
        
        context.update({
            'total_users': total_users or 0,
            'total_comments': total_comments,
            'total_predictions': total_predictions,
            'high_quality_count': high_quality,
            'low_quality_count': low_quality,
            'grade_a_count': grade_a,
            'grade_b_count': grade_b,
            'grade_c_count': grade_c,
            'grade_d_count': grade_d,
            'recent_predictions': recent_predictions,
            'trend_dates': dates,
            'trend_counts': counts,
        })
        
        return context


@csrf_exempt
def api_predict(request):
    """API接口：单条评论预测"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            text = data.get('text', '')

            if not text:
                return JsonResponse({'error': '缺少text参数'}, status=400)

            model_loader = ModelLoader()
            result = model_loader.predict(text)

            # 保存到数据库
            comment = Comment(
                content=text,
                predicted_quality=result['predicted_quality'],
                quality_score=result['quality_score'],
                confidence=result['confidence'],
                low_quality_prob=result['probabilities']['低质量'],
                high_quality_prob=result['probabilities']['高质量']
            )
            comment.save()

            return JsonResponse(result)

        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON解析错误'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'error': '仅支持POST请求'}, status=405)


@login_required
def download_results(request, pk):
    """下载批量预测结果"""
    batch_task = get_object_or_404(BatchPrediction, pk=pk)

    if batch_task.results_file:
        response = HttpResponse(batch_task.results_file.read(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{batch_task.name}_results.csv"'
        return response

    messages.error(request, '结果文件不存在')
    return redirect('batch_predict')