from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, UpdateView, DeleteView, FormView
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.contrib import messages
from .models import UserProfile

@login_required
def admin_dashboard(request):
    """管理员后台管理界面"""
    # 获取统计数据
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    
    # 获取评论和评估统计数据
    try:
        from comment_quality.models import Comment, BatchPrediction
        total_comments = Comment.objects.count()
        total_predictions = BatchPrediction.objects.count()
    except:
        total_comments = 0
        total_predictions = 0
    
    # 获取最近注册的用户
    recent_users = User.objects.select_related('userprofile').order_by('-date_joined')[:5]
    
    context = {
        'total_users': total_users,
        'active_users': active_users,
        'total_comments': total_comments,
        'total_predictions': total_predictions,
        'recent_users': recent_users,
    }
    
    return render(request, 'accounts/admin_dashboard.html', context)

@login_required
def user_management(request):
    """用户管理主页"""
    # 获取搜索参数
    username = request.GET.get('username', '')
    email = request.GET.get('email', '')
    role = request.GET.get('role', '')
    status = request.GET.get('status', '')
    
    # 构建查询
    users = User.objects.select_related('userprofile').all()
    
    # 根据搜索参数过滤
    if username:
        users = users.filter(username__icontains=username)
    if email:
        users = users.filter(email__icontains=email)
    if role:
        users = users.filter(userprofile__role=role)
    if status:
        if status == 'active':
            users = users.filter(is_active=True)
        elif status == 'inactive':
            users = users.filter(is_active=False)
    
    # 按注册时间倒序排序
    users = users.order_by('-date_joined')
    
    return render(request, 'accounts/user_management.html', {'users': users})

class UserUpdateView(UpdateView):
    """更新用户信息"""
    model = User
    template_name = 'accounts/user_update.html'
    fields = ['username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff']
    success_url = reverse_lazy('accounts:user_management')
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # 获取用户的UserProfile
        user = self.get_object()
        try:
            context['user_profile'] = user.userprofile
        except UserProfile.DoesNotExist:
            context['user_profile'] = None
        return context
    
    def form_valid(self, form):
        response = super().form_valid(form)
        # 处理角色更新
        user = self.object
        role = self.request.POST.get('role')
        if role:
            try:
                user_profile = user.userprofile
                user_profile.role = role
                user_profile.save()
            except UserProfile.DoesNotExist:
                UserProfile.objects.create(user=user, role=role)
        messages.success(self.request, '用户信息更新成功！')
        return response

class UserDeleteView(DeleteView):
    """删除用户"""
    model = User
    template_name = 'accounts/user_delete.html'
    success_url = reverse_lazy('accounts:user_management')
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, '用户删除成功！')
        return super().delete(request, *args, **kwargs)

class RegisterView(FormView):
    """用户注册"""
    form_class = UserCreationForm
    template_name = 'comment_quality/register.html'
    success_url = reverse_lazy('comment_quality:index')
    
    def form_valid(self, form):
        user = form.save()
        # 自动登录
        login(self.request, user)
        messages.success(self.request, '注册成功！欢迎使用知乎评论质量评估系统。')
        return super().form_valid(form)

class LoginView(FormView):
    """用户登录"""
    form_class = AuthenticationForm
    template_name = 'comment_quality/login.html'
    success_url = reverse_lazy('comment_quality:index')
    
    def form_valid(self, form):
        user = form.get_user()
        login(self.request, user)
        messages.success(self.request, f'登录成功！欢迎回来，{user.username}。')
        return super().form_valid(form)

def logout_view(request):
    """用户退出登录"""
    logout(request)
    messages.success(request, '已成功退出登录。')
    return redirect('comment_quality:index')
