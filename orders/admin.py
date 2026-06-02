from django.contrib import admin
from .models import Client, Order, OrderPassport, Service, OrderService, ProductType


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['last_name', 'first_name', 'phone', 'email']
    search_fields = ['last_name', 'first_name', 'phone']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['number', 'client', 'created_date', 'status', 'receiver']
    list_filter = ['status', 'created_date']
    search_fields = ['number', 'client__last_name']
    raw_id_fields = ['client', 'receiver']
    date_hierarchy = 'created_date'

@admin.register(OrderPassport)
class OrderPassportAdmin(admin.ModelAdmin):
    list_display = ['order', 'cutter']
    raw_id_fields = ['order', 'cutter']

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'price']

@admin.register(OrderService)
class OrderServiceAdmin(admin.ModelAdmin):
    list_display = ['order', 'service', 'quantity', 'price_at_time']

    @admin.register(ProductType)
    class ProductTypeAdmin(admin.ModelAdmin):
        list_display = ('id', 'name')