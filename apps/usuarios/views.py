from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from ..usuarios.models import UsuarioCad
from ..usuarios.forms import EditarPerfilForm, UserCreationUsuario


class CadastrarUser(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = UsuarioCad
    form_class = UserCreationUsuario
    template_name = 'usuarios/adicionar_usuario.html'
    success_message = 'Cadastro Realizado com sucesso!'
    success_url = reverse_lazy('login')


class EditarPerfilView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = EditarPerfilForm
    template_name = 'usuarios/editar_perfil.html'
    success_message = 'Perfil atualizado!'

    def get_object(self):
        return self.request.user

    def get_success_url(self):
        return reverse_lazy('album:perfil')
