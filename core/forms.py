from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import UserPreference

class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': "Nom d'utilisateur",
        'autofocus': True
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Mot de passe'
    }))

class UserPreferenceForm(forms.ModelForm):
    class Meta:
        model = UserPreference
        exclude = ['user']
        widgets = {
            'mode': forms.Select(attrs={'class': 'form-control'}),
            'temp_max': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'temp_min': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'gas_threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'smoke_threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'co_threshold': forms.NumberInput(attrs={'class': 'form-control'}), 
            'notification_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@exemple.com'}),
            'notifications_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }