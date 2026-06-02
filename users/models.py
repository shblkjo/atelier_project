from django.db import models
from django.contrib.auth.models import User


class Employee(models.Model):
    ROLE_CHOICES = (
        ('receiver', 'Приемщик'),
        ('cutter', 'Закройщик'),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    phone = models.CharField(max_length=20)

    hire_date = models.DateField(
        verbose_name='Дата приема на работу'
    )

    def __str__(self):
        return f'{self.user.get_full_name()} ({self.get_role_display()})'