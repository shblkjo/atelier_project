from django.shortcuts import redirect
from django.contrib import messages


class ReceiverRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not hasattr(request.user, 'employee'):
            messages.error(request, 'Нет доступа')
            return redirect('orders:home')

        if request.user.employee.role != 'receiver':
            messages.error(request, 'Доступ только для приемщика')
            return redirect('orders:home')

        return super().dispatch(request, *args, **kwargs)


class CutterRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not hasattr(request.user, 'employee'):
            messages.error(request, 'Нет доступа')
            return redirect('orders:home')

        if request.user.employee.role != 'cutter':
            messages.error(request, 'Доступ только для закройщика')
            return redirect('orders:home')

        return super().dispatch(request, *args, **kwargs)