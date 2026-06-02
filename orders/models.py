from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum, F


class Client(models.Model):
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    patronymic = models.CharField(max_length=100, blank=True, verbose_name='Отчество')
    phone = models.CharField(max_length=20, verbose_name='Номер телефона')
    email = models.EmailField(verbose_name='Электронная почта')

    def __str__(self):
        return f'{self.last_name} {self.first_name}'


class Service(models.Model):
    name = models.CharField(max_length=255, verbose_name='Название')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Стоимость')

    def __str__(self):
        return self.name


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = 'NW', 'Новый'
        IN_WORK = 'IW', 'В работе'
        FITTING = 'FT', 'Примерка'
        READY = 'RD', 'Готов'
        CLOSED = 'CL', 'Закрыт'

    number = models.CharField(max_length=50, unique=True, verbose_name='Номер заказа')
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name = 'Клиент'
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='received_orders',
        verbose_name='Приемщик'

    )
    cutter = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cut_orders',
        verbose_name='Закройщик'
    )
    created_date = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    product_type = models.ForeignKey('ProductType', on_delete=models.PROTECT, verbose_name='Вид изделия')
    initial_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0,  verbose_name='Первоначальная стоимость')
    material_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Стоимость материалов')
    work_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Стоимость работы')
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Итоговая стоимость')
    desired_completion_date = models.DateField(verbose_name='Желаемая дата готовности')
    notes = models.TextField(blank=True, verbose_name='Примечание')
    status = models.CharField(
        max_length=2,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name='Статус заказа'
    )
    services = models.ManyToManyField(
        Service,
        through='OrderService'
    )

    def calculate_total(self):
        services_total = self.order_services.aggregate(
            total=Sum(F('price_at_time') * F('quantity'))
        )['total'] or 0
        self.total_cost = (
            self.initial_cost +
            self.material_cost +
            self.work_cost +
            services_total
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        self.calculate_total()

        super().save(update_fields=['total_cost'])

    def __str__(self):
        return self.number


class OrderPassport(models.Model):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='passport',
        verbose_name='Паспорт заказа'

    )
    cutter = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Закройщик'
    )
    measurements = models.TextField(blank=True,  verbose_name='Мерки клиента')
    first_fitting_date = models.DateField(null=True, blank=True, verbose_name='Дата примерки')
    fabric_materials = models.TextField(blank=True, verbose_name='Ткань и материалы')
    features = models.TextField(blank=True, verbose_name='Особенности')
    stage_notes = models.TextField(blank=True, verbose_name='Этапы исполнения')

    def __str__(self):
        return f'Паспорт заказа {self.order.number}'


class OrderService(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_services'
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price_at_time = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def total_price(self):
        return self.price_at_time * self.quantity

    def __str__(self):
        return f'{self.service.name} ({self.order.number})'

class ProductType(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Наименование изделия'
    )
    def __str__(self):
        return self.name