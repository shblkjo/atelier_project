from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.utils import timezone
from django.core.mail import send_mail
from datetime import timedelta
import csv
from openpyxl import Workbook
from openpyxl.styles import Font

from .models import Client, Order, OrderPassport, Service, OrderService
from .forms import (
    ClientForm,
    OrderForm,
    OrderPassportForm,
    OrderServiceForm
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(
    TTFont(
        'TimesNewRoman',
        'C:/Windows/Fonts/times.ttf'
    )
)

def home(request):
    if not request.user.is_authenticated:
        return render(request, 'orders/home.html')

    context = {}
    employee = getattr(request.user, 'employee', None)

    if employee and employee.role == 'receiver':
        context['new_orders_count'] = Order.objects.filter(status='NW').count()
        context['total_clients'] = Client.objects.count()
        context['total_orders'] = Order.objects.count()
        context['recent_orders'] = Order.objects.all().order_by('-created_date')[:5]

    elif employee and employee.role == 'cutter':
        my_orders = Order.objects.filter(cutter=request.user) # Убедитесь, что поле cutter связано с User
        context['my_orders_count'] = my_orders.count()
        context['fitting_orders_count'] = my_orders.filter(status='FT').count()
        context['ready_orders_count'] = my_orders.filter(status='RD').count()
        context['my_orders'] = my_orders.order_by('-created_date')[:5]

    return render(request, 'orders/home.html', context)


class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'orders/client_list.html'
    context_object_name = 'clients'
    paginate_by = 10
    def get_queryset(self):
        queryset = Client.objects.all()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(last_name__icontains=search) |
                Q(first_name__icontains=search) |
                Q(phone__icontains=search)
            )
        return queryset


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'orders/client_form.html'
    success_url = reverse_lazy('orders:client_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.employee.role != 'receiver':
            messages.error(request, 'Доступ запрещен')
            return redirect('orders:home')

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Клиент успешно создан')
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'orders/client_form.html'
    success_url = reverse_lazy('orders:client_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.employee.role != 'receiver':
            messages.error(request, 'Доступ запрещен')
            return redirect('orders:home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Данные клиента обновлены')
        return super().form_valid(form)


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'orders/client_confirm_delete.html'
    success_url = reverse_lazy('orders:client_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Клиент удален')
        return super().delete(request, *args, **kwargs)


class OrderListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/order_list.html'
    context_object_name = 'orders'
    paginate_by = 15

    def get_queryset(self):
        user = self.request.user
        queryset = Order.objects.all()

        employee = getattr(self.request.user, 'employee', None)

        if employee and employee.role == 'cutter':
            queryset = queryset.filter(cutter=self.request.user)

        if hasattr(user, 'employee') and user.employee.role == 'cutter':
            queryset = queryset.filter(cutter=user)

        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        search = self.request.GET.get('search')
        if search:
            # --- Проверка #2: Поиск без учета регистра ---
            queryset = queryset.filter(
                Q(number__icontains=search) |
                Q(client__last_name__icontains=search)
            )

        date_filter = self.request.GET.get('date_filter')
        if date_filter == 'today':
            queryset = queryset.filter(created_date__date=timezone.now().date())
        elif date_filter == 'week':
            week_ago = timezone.now().date() - timedelta(days=7)
            queryset = queryset.filter(created_date__date__gte=week_ago)
        elif date_filter == 'month':
            month_ago = timezone.now().date() - timedelta(days=30)
            queryset = queryset.filter(created_date__date__gte=month_ago)

        return queryset.order_by('-created_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = Order.Status.choices
        context['current_status'] = self.request.GET.get('status', '')
        context['current_date_filter'] = self.request.GET.get('date_filter', '')
        return context


class OrderCreateView(LoginRequiredMixin, CreateView):
    model = Order
    form_class = OrderForm
    template_name = 'orders/order_form.html'

    def dispatch(self, request, *args, **kwargs):
        if not hasattr(request.user, 'employee'):
            messages.error(request, 'Доступ запрещен')
            return redirect('orders:home')
        if request.user.employee.role != 'receiver':
            messages.error(request, 'Доступ только для приемщика')
            return redirect('orders:home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.receiver = self.request.user
        response = super().form_valid(form)
        send_mail(
            subject='Создан новый заказ',
            message=(
                f'Здравствуйте!\n\n'
                f'Ваш заказ №{self.object.number} успешно создан в нашем ателье.\n\n'
                f'Спасибо, что выбрали нас!'
            ),
            from_email='admin@atelier.com',
            recipient_list=[self.object.client.email],
            fail_silently=True,
        )
        messages.success(self.request, 'Заказ успешно создан')
        return response

    def get_success_url(self):
        return reverse_lazy('orders:order_detail', kwargs={'pk': self.object.pk})


class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_detail.html'
    context_object_name = 'order'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        try:
            context['passport'] = self.object.passport
        except OrderPassport.DoesNotExist:
            context['passport'] = None
        context['order_services'] = self.object.order_services.all()
        added_services = self.object.services.values_list('id', flat=True)
        context['available_services'] = Service.objects.exclude(
            id__in=added_services
        )

        return context


class OrderUpdateView(LoginRequiredMixin, UpdateView):
    model = Order
    form_class = OrderForm
    template_name = 'orders/order_form.html'

    def form_valid(self, form):
        messages.success(self.request, 'Заказ обновлен')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('orders:order_detail', kwargs={'pk': self.object.pk})


class OrderDeleteView(LoginRequiredMixin, DeleteView):
    model = Order
    template_name = 'orders/order_confirm_delete.html'
    success_url = reverse_lazy('orders:order_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Заказ удален')
        return super().delete(request, *args, **kwargs)


class OrderPassportUpdateView(LoginRequiredMixin, UpdateView):
    model = OrderPassport
    form_class = OrderPassportForm
    template_name = 'orders/passport_form.html'

    def get_object(self, queryset=None):
        order = get_object_or_404(Order, pk=self.kwargs['pk'])
        passport, created = OrderPassport.objects.get_or_create(order=order)
        return passport

    def dispatch(self, request, *args, **kwargs):
        passport = self.get_object()
        if hasattr(request.user, 'employee') and request.user.employee.role == 'cutter':
            if passport.order.cutter != request.user:
                messages.error(request, 'Это не ваш заказ. Вы можете редактировать только свои заказы.')
                return redirect('orders:order_list')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):

        old_status = Order.objects.get(
            pk=form.instance.order.pk
        ).status

        # Назначаем закройщика
        if not form.instance.cutter:
            form.instance.cutter = self.request.user

        # Если есть мерки статус "В работе"
        if form.instance.measurements and form.instance.order.status == 'NW':
            form.instance.order.status = 'IW'
        form.instance.order.save()

        if old_status != form.instance.order.status:

            if form.cleaned_data.get('fitting_dates'):
                send_mail(
                    subject='Назначена примерка',
                    message=(
                        f'Для заказа №{form.instance.order.number} '
                        f'назначена примерка.\n\n'
                        f'Даты: {", ".join(form.cleaned_data["fitting_dates"])}'
                    ),
                    from_email='admin@atelier.com',
                    recipient_list=[
                        form.instance.order.client.email
                    ],
                    fail_silently=True
                )
            client_email = form.instance.order.client.email
            if client_email:
                send_mail(
                    subject='Статус заказа изменен',
                    message=(
                        f'Здравствуйте!\n\n'
                        f'Статус вашего заказа №{form.instance.order.number} изменен.\n'
                        f'Новый статус: {form.instance.order.get_status_display()}'
                    ),
                    from_email='admin@atelier.com',
                    recipient_list=[client_email],
                    fail_silently=True
                )
        messages.success(self.request, 'Паспорт заказа обновлен!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('orders:order_detail', kwargs={'pk': self.object.order.pk})


class ServiceListView(LoginRequiredMixin, ListView):
    model = Service
    template_name = 'orders/service_list.html'
    context_object_name = 'services'

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset

class ServiceCreateView(LoginRequiredMixin, CreateView):
    model = Service
    fields = ['name', 'price']
    template_name = 'orders/service_form.html'
    success_url = reverse_lazy('orders:service_list')


class ServiceUpdateView(LoginRequiredMixin, UpdateView):
    model = Service
    fields = ['name', 'price']
    template_name = 'orders/service_form.html'
    success_url = reverse_lazy('orders:service_list')


class ServiceDeleteView(LoginRequiredMixin, DeleteView):
    model = Service
    template_name = 'orders/service_confirm_delete.html'
    success_url = reverse_lazy('orders:service_list')

def export_orders_excel(request):

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Заказы'
    headers = [
        'Номер заказа',
        'Клиент',
        'Дата создания',
        'Изделие',
        'Статус',
        'Стоимость'
    ]
    for col_num, header in enumerate(headers, 1):
        cell = sheet.cell(row=1, column=col_num)
        cell.value = header
        cell.font = Font(bold=True)
    orders = Order.objects.all()
    for row_num, order in enumerate(orders, 2):

        sheet.cell(row=row_num, column=1).value = order.number
        sheet.cell(row=row_num, column=2).value = str(order.client)
        sheet.cell(row=row_num, column=3).value = (
            order.created_date.strftime('%d.%m.%Y')
        )
        sheet.cell(row=row_num, column=4).value = order.product_type.name
        sheet.cell(row=row_num, column=5).value = (
            order.get_status_display()
        )
        sheet.cell(row=row_num, column=6).value = float(order.total_cost)
    response = HttpResponse(
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )
    response['Content-Disposition'] = (
        'attachment; filename=orders.xlsx'
    )
    workbook.save(response)

    return response

def add_service_to_order(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    if request.method == 'POST':
        form = OrderServiceForm(request.POST)
        if form.is_valid():
            order_service = form.save(commit=False)
            order_service.order = order
            order_service.price_at_time = order_service.service.price
            order_service.save()

            # Пересчет общей стоимости
            services_total = sum(s.price_at_time * s.quantity for s in order.order_services.all())
            order.total_cost = order.initial_cost + order.material_cost + order.work_cost + services_total
            order.save()

            messages.success(request, 'Услуга добавлена к заказу')
    return redirect('orders:order_detail', pk=order_pk)


def remove_service_from_order(request, order_pk, service_pk):
    order_service = get_object_or_404(OrderService, id=service_pk, order_id=order_pk)
    order = order_service.order
    order_service.delete()

    # Пересчет общей стоимости
    services_total = sum(s.price_at_time * s.quantity for s in order.order_services.all())
    order.total_cost = order.initial_cost + order.material_cost + order.work_cost + services_total
    order.save()

    messages.success(request, 'Услуга удалена из заказа')
    return redirect('orders:order_detail', pk=order_pk)

def client_orders_report(request, client_id):

    client = get_object_or_404(
        Client,
        pk=client_id
    )
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Заказы клиента'
    headers = [
        'Номер заказа',
        'Дата',
        'Изделие',
        'Статус',
        'Стоимость'
    ]

    for col_num, header in enumerate(headers, 1):

        cell = sheet.cell(row=1, column=col_num)
        cell.value = header
        cell.font = Font(bold=True)

    for row_num, order in enumerate(client.orders.all(),2):

        sheet.cell(row=row_num, column=1).value = order.number
        sheet.cell(row=row_num,column=2).value = order.created_date.strftime('%d.%m.%Y')
        sheet.cell(row=row_num, column=3).value = order.product_type.name
        sheet.cell(row=row_num, column=4).value = order.get_status_display()
        sheet.cell(row=row_num,column=5).value = float(order.total_cost)

    response = HttpResponse(
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    response['Content-Disposition'] = (
        'attachment; filename=client_orders.xlsx'
    )

    workbook.save(response)

    return response

def status_report(request):

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = 'Статусы'

    sheet['A1'] = 'Статус'
    sheet['B1'] = 'Количество'

    sheet['A1'].font = Font(bold=True)
    sheet['B1'].font = Font(bold=True)

    row = 2

    for status_code, status_name in Order.Status.choices:

        count = Order.objects.filter(status=status_code).count()
        sheet.cell(row=row,column=1).value = status_name
        sheet.cell(row=row,column=2).value = count
        row += 1

    response = HttpResponse(
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    response['Content-Disposition'] = (
        'attachment; filename=status_report.xlsx'
    )

    workbook.save(response)

    return response

def order_pdf(request, pk):
    order = get_object_or_404(Order, pk=pk)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="order_{order.number}.pdf"'
    )

    doc = SimpleDocTemplate(response)
    styles = getSampleStyleSheet()

    for style in styles.byName.values():
        style.fontName = 'TimesNewRoman'

    elements = []

    elements.append(Paragraph('БЛАНК ЗАКАЗА',styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f'Номер заказа: {order.number}', styles['Normal']))
    elements.append(Paragraph(f'Клиент: {order.client}', styles['Normal']) )
    elements.append(Paragraph(f'Изделие: {order.product_type}',styles['Normal']))
    elements.append(Paragraph(f'Стоимость: {order.total_cost} ₽',styles['Normal']))
    elements.append(Paragraph(f'Дата готовности: {order.desired_completion_date}',styles['Normal']))
    elements.append(Spacer(1, 30))
    elements.append(Paragraph('Подпись заказчика __________________',styles['Normal']))
    elements.append(Paragraph(f'Дата создания заказа: {order.created_date}',styles['Normal']))

    doc.build(elements)

    return response

def passport_pdf(request, pk):
    order = get_object_or_404(Order, pk=pk)
    passport = order.passport
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="passport_{order.number}.pdf"'
    )

    doc = SimpleDocTemplate(response)
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = 'TimesNewRoman'

    elements = []
    elements.append(Paragraph(f'ПАСПОРТ ЗАКАЗА №{order.number}',styles['Title']))
    elements.append(Paragraph(f'Закройщик: {passport.cutter.last_name} {passport.cutter.first_name}',styles['Normal']))
    elements.append(Paragraph(f'Мерки: {passport.measurements}',styles['Normal']))
    elements.append(Paragraph(f'Материалы: {passport.fabric_materials}',styles['Normal']))
    elements.append(Paragraph(f'Особенности: {passport.features}',styles['Normal']))
    elements.append(Paragraph(f'Этапы: {passport.stage_notes}',styles['Normal']))
    doc.build(elements)
    return response