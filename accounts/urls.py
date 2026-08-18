from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('management/', views.user_management, name='user_management'),
    path('user/update/<int:pk>/', views.UserUpdateView.as_view(), name='user_update'),
    path('user/delete/<int:pk>/', views.UserDeleteView.as_view(), name='user_delete'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.logout_view, name='logout'),
]
