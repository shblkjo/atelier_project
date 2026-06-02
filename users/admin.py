from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Employee


class EmployeeInline(admin.StackedInline):
    model = Employee
    can_delete = False
    fields = ['role', 'phone', 'hire_date']


class CustomUserAdmin(UserAdmin):
    inlines = [EmployeeInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'get_role']
    list_filter = ['is_staff', 'is_superuser', 'is_active']

    def get_role(self, obj):
        if hasattr(obj, 'employee'):
            return obj.employee.get_role_display()
        return 'Не назначена'

    get_role.short_description = 'Роль'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee')

# Перерегистрируем User модель
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'role', 'phone', 'hire_date']
    list_filter = ['role', 'hire_date']
    search_fields = ['user__last_name', 'user__first_name', 'phone']

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    get_full_name.short_description = 'ФИО сотрудника'