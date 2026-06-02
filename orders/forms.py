from django import forms
from django.core.exceptions import ValidationError
import re
from .models import Client, Order, OrderPassport, OrderService
from django.contrib.auth.models import User

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = '__all__'

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not re.match(r'^\+7\d{10}$', phone):
            raise ValidationError(
                'Телефон должен быть в формате +79991234567'
            )
        return phone


class OrderForm(forms.ModelForm):

    class Meta:
        model = Order
        fields = [
            'number',
            'client',
            'cutter',
            'product_type',
            'initial_cost',
            'material_cost',
            'work_cost',
            'desired_completion_date',
            'notes',
            'status',
        ]
        widgets = {
            'desired_completion_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 4}),
            'cutter': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        cutters = User.objects.filter(
            employee__role='cutter'
        )

        self.fields['cutter'].queryset = cutters

        self.fields['cutter'].label_from_instance = (
            lambda obj: f'{obj.last_name} {obj.first_name}'
        )


class OrderPassportForm(forms.ModelForm):

    status = forms.ChoiceField(
        choices=Order.Status.choices,
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        label='Статус заказа'
    )

    class Meta:
        model = OrderPassport

        fields = [
            'cutter',
            'status',
            'measurements',
            'first_fitting_date',
            'fabric_materials',
            'features',
            'stage_notes'
        ]

        widgets = {
            'cutter': forms.Select(attrs={'class': 'form-control'}),
            'measurements': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'fabric_materials': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'features': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'stage_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'first_fitting_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def save(self, commit=True):

        passport = super().save(commit=False)
        passport.order.status = self.cleaned_data['status']
        passport.order.save()
        if commit:
            passport.save()
        return passport

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        cutters = User.objects.filter(employee__role='cutter')

        self.fields['cutter'].queryset = cutters
        self.fields['cutter'].label_from_instance = (
            lambda obj: f'{obj.last_name} {obj.first_name}'
        )
        if self.instance.pk: self.initial['status'] = self.instance.order.status


class OrderServiceForm(forms.ModelForm):
    class Meta:
        model = OrderService
        fields = ['service', 'quantity']