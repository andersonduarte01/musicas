from django import forms
from ..usuarios.models import UsuarioCad
from ..core.models import Usuario
from django.core.exceptions import ValidationError


class UserCreationUsuario(forms.ModelForm):
    password1 = forms.CharField(label='Senha', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirmar Senha', widget=forms.PasswordInput)

    class Meta:
        model = UsuarioCad
        fields = ('email', 'nome', 'data_nascimento', 'sexo')

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Senhas não coincidem.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user

class EditarPerfilForm(forms.ModelForm):
    class Meta:
        model  = Usuario
        fields = ('nome', 'bio', 'foto_perfil')
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }
