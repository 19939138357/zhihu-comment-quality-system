from django.shortcuts import redirect, HttpResponseForbidden
from django.contrib import messages

# 自定义装饰器，用于检查用户角色
def role_required(roles):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, '请先登录')
                return redirect('accounts:login')
            
            try:
                user_role = request.user.userprofile.role
                if user_role not in roles:
                    messages.error(request, '权限不足')
                    return HttpResponseForbidden('权限不足')
            except AttributeError:
                messages.error(request, '用户资料不存在')
                return HttpResponseForbidden('用户资料不存在')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
