# users/decorators.py
from django.core.exceptions import PermissionDenied
from functools import wraps

def receiver_required(view_func):
    """Декоратор для проверки роли Приемщика"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied
        if hasattr(request.user, 'employee') and request.user.employee.role == 'receiver':
            return view_func(request, *args, **kwargs)
        raise PermissionDenied
    return wrapper

def cutter_required(view_func):
    """Декоратор для проверки роли Закройщика"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied
        if hasattr(request.user, 'employee') and request.user.employee.role == 'cutter':
            return view_func(request, *args, **kwargs)
        raise PermissionDenied
    return wrapper

def both_roles_required(view_func):
    """Декоратор для проверки любой роли"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied
        if hasattr(request.user, 'employee') and request.user.employee.role in ['receiver', 'cutter']:
            return view_func(request, *args, **kwargs)
        raise PermissionDenied
    return wrapper