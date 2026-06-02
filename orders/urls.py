from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Главная страница
    path('', views.home, name='home'),

    # Клиенты
    path('clients/', views.ClientListView.as_view(), name='client_list'),
    path('clients/create/', views.ClientCreateView.as_view(), name='client_create'),
    path('clients/<int:pk>/update/', views.ClientUpdateView.as_view(), name='client_update'),
    path('clients/<int:pk>/delete/', views.ClientDeleteView.as_view(), name='client_delete'),

    # Заказы
    path('orders/', views.OrderListView.as_view(), name='order_list'),
    path('orders/create/', views.OrderCreateView.as_view(), name='order_create'),
    path('orders/<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('orders/<int:pk>/update/', views.OrderUpdateView.as_view(), name='order_update'),
    path('orders/<int:pk>/delete/', views.OrderDeleteView.as_view(), name='order_delete'),

    # Паспорт заказа (для закройщика)
    path('orders/<int:pk>/passport/', views.OrderPassportUpdateView.as_view(), name='passport_update'),

    # Услуги
    path('services/', views.ServiceListView.as_view(), name='service_list'),
    path('services/create/', views.ServiceCreateView.as_view(), name='service_create'),
    path('services/<int:pk>/update/', views.ServiceUpdateView.as_view(), name='service_update'),
    path('services/<int:pk>/delete/', views.ServiceDeleteView.as_view(), name='service_delete'),

    # Добавление/удаление услуг к заказу
    path('orders/<int:order_pk>/add-service/', views.add_service_to_order, name='add_service_to_order'),
    path('orders/<int:order_pk>/remove-service/<int:service_pk>/', views.remove_service_from_order, name='remove_service_from_order'),

    # Отчеты
    path('reports/orders-excel/', views.export_orders_excel, name='export_orders_excel'),
    path('reports/client-orders/<int:client_id>/', views.client_orders_report, name='client_orders_report'),
    path('reports/status/', views.status_report, name='status_report'),


    path('orders/<int:pk>/pdf/', views.order_pdf, name='order_pdf'),

    path('orders/<int:pk>/passport-pdf/', views.passport_pdf, name='passport_pdf'),

]