import hashlib

from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from django.db import models
from stdimage import StdImageField


class UsuarioManager(BaseUserManager):
    def create_user(self, email, nome, password=None):
        if not email:
            raise ValueError('Digite um email válido.')
        user = self.model(
            email=self.normalize_email(email),
            nome=nome,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, nome, password=None):
        user = self.create_user(email, password=password, nome=nome)
        user.is_admin = True
        user.tipo_usuario = 'admin'
        user.save(using=self._db)
        return user


class Usuario(AbstractBaseUser):
    TIPO_USUARIO = [
        ('admin',     'Administrador'),
        ('moderador', 'Moderador'),
        ('criador',   'Criador'),
        ('ouvinte',   'Ouvinte'),
    ]

    email           = models.EmailField(verbose_name='Email', max_length=255, unique=True)
    nome            = models.CharField(verbose_name='Nome', max_length=255)
    tipo_usuario    = models.CharField(
                          max_length=20, choices=TIPO_USUARIO,
                          default='ouvinte', verbose_name='Tipo de Usuário'
                      )
    foto_perfil     = StdImageField(
                          upload_to='perfil/',
                          variations={'thumbnail': {'width': 150, 'height': 150}},
                          null=True, blank=True, delete_orphans=True,
                          verbose_name='Foto de Perfil'
                      )
    bio             = models.TextField(blank=True, null=True, verbose_name='Bio')
    tempo_total_seg = models.PositiveIntegerField(
                          default=0, verbose_name='Tempo Total Ouvido (seg)'
                      )
    is_active       = models.BooleanField(default=True)
    is_admin        = models.BooleanField(default=False)
    cadastrado_em   = models.DateTimeField(auto_now_add=True)
    atualizado_em   = models.DateTimeField(auto_now=True)

    objects = UsuarioManager()

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['nome']

    def __str__(self):
        return self.email

    def has_perm(self, perm, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True

    @property
    def is_staff(self):
        return self.is_admin

    @property
    def tempo_formatado(self):
        horas   = self.tempo_total_seg // 3600
        minutos = (self.tempo_total_seg % 3600) // 60
        return f"{horas}h {minutos}m"

    @property
    def cor_fallback(self):
        return '#' + hashlib.md5(self.email.encode()).hexdigest()[:6]

    @property
    def artistas_favoritos(self):
        from django.db.models import Count
        from apps.album.models import Artista, HistoricoReproducao
        top = (
            HistoricoReproducao.objects
            .filter(usuario=self)
            .values('musica__album__artista_id')
            .annotate(total=Count('id'))
            .order_by('-total')[:3]
        )
        ids = [r['musica__album__artista_id'] for r in top]
        return Artista.objects.filter(pk__in=ids)

    class Meta:
        verbose_name        = 'Usuário'
        verbose_name_plural = 'Usuários'
