# comment_quality/urls.py
from django.urls import path
from . import views

app_name = 'comment_quality'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('predict/', views.PredictView.as_view(), name='predict'),
    path('batch-predict/', views.BatchPredictView.as_view(), name='batch_predict'),
    path('batch-predict/<int:pk>/', views.BatchPredictResultsView.as_view(), name='batch_predict_results'),
    path('batch-predict/<int:pk>/download/', views.download_results, name='download_results'),
    path('analyze/', views.AnalyzeView.as_view(), name='analyze'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('data-screen/', views.DataScreenView.as_view(), name='data_screen'),
    path('api/predict/', views.api_predict, name='api_predict'),
]

