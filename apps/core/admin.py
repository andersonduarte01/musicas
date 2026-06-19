from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .forms import UserChangeForm, UserCreationForm
from .models import Usuario


class UserAdmin(BaseUserAdmin):
    form     = UserChangeForm
    add_form = UserCreationForm

    list_display   = ('email', 'nome', 'tipo_usuario', 'is_admin', 'is_active')
    list_filter    = ('tipo_usuario', 'is_admin', 'is_active')
    search_fields  = ('email', 'nome')
    ordering       = ('email',)
    filter_horizontal = ()

    fieldsets = (
        (None,             {'fields': ('email', 'password')}),
        ('Dados Pessoais', {'fields': ('nome', 'bio', 'foto_perfil')}),
        ('Permissões',     {'fields': ('tipo_usuario', 'is_admin', 'is_active')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'nome', 'password1', 'password2'),
        }),
    )


admin.site.register(Usuario, UserAdmin)
