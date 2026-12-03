from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from modelApp.models import FiguraFumo


class FiguraFumoForm(forms.ModelForm):
    class Meta:
        model = FiguraFumo
        fields = [
            'franquicia',
            'nombre',
            'personaje',
            'fabricante',
            'escala',
            'precio',
            'stock',
            'descripcion',
            'imagen',
            'activo',
            'destacado',
        ]
        labels = {
            'franquicia': 'Franquicia',
            'nombre': 'Nombre del producto',
            'personaje': 'Personaje',
            'fabricante': 'Fabricante',
            'escala': 'Escala',
            'precio': 'Precio (CLP)',
            'stock': 'Unidades disponibles',
            'descripcion': 'Descripción',
            'imagen': 'Imagen del producto',
            'activo': 'Visible en el catálogo',
            'destacado': 'Destacar en portada',
        }
        widgets = {
            'franquicia': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'personaje': forms.TextInput(attrs={'class': 'form-control'}),
            'fabricante': forms.TextInput(attrs={'class': 'form-control'}),
            'escala': forms.TextInput(attrs={'class': 'form-control'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'imagen': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class RegistroColeccionistaForm(UserCreationForm):
    first_name = forms.CharField(label='Nombre', max_length=150)
    last_name = forms.CharField(label='Apellido', max_length=150)
    email = forms.EmailField(label='Correo electrónico')

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control rounded-0'

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.first_name = self.cleaned_data['first_name']
        usuario.last_name = self.cleaned_data['last_name']
        usuario.email = self.cleaned_data['email']
        usuario.is_staff = False
        usuario.is_superuser = False
        if commit:
            usuario.save()
        return usuario


class LoginColeccionistaForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control rounded-0'})
        self.fields['password'].widget.attrs.update({'class': 'form-control rounded-0'})
