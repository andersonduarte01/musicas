import hashlib
from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify
from stdimage import StdImageField

from ..core.models import Usuario


NACIONALIDADE = [
    ('NACIONAL', 'Nacional'),
    ('INTERNACIONAL', 'Internacional'),
]


class Tag(models.Model):
    nome = models.CharField(max_length=100, unique=True, verbose_name='Tag')
    slug = models.SlugField(unique=True, max_length=120)
    cor  = models.CharField(max_length=7, blank=True, null=True, verbose_name='Cor')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nome)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome

    @property
    def cor_exibicao(self):
        if self.cor:
            return self.cor
        return '#' + hashlib.md5(self.nome.encode()).hexdigest()[:6]

    class Meta:
        verbose_name = 'Tag'
        ordering     = ['nome']


class Estilo(models.Model):
    NACIONALIDADE_CHOICES = [
        ('NACIONAL', 'Nacional'),
        ('INTERNACIONAL', 'Internacional'),
    ]

    estilo        = models.CharField(verbose_name='Gênero', max_length=155)
    slug          = models.SlugField(unique=True, max_length=180)
    pai           = models.ForeignKey(
                        'self', on_delete=models.SET_NULL,
                        null=True, blank=True,
                        related_name='subgeneros',
                        verbose_name='Gênero Pai'
                    )
    nacionalidade = models.CharField(
                        verbose_name='Nacionalidade', max_length=50,
                        choices=NACIONALIDADE_CHOICES
                    )
    descricao     = models.TextField(blank=True, null=True, verbose_name='Descrição')
    imagem        = StdImageField(
                        upload_to='generos/', null=True, blank=True,
                        variations={'thumbnail': {'width': 300, 'height': 300}},
                        delete_orphans=True
                    )
    cor_destaque  = models.CharField(
                        max_length=7, blank=True, null=True,
                        verbose_name='Cor Destaque'
                    )

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.estilo)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.estilo

    @property
    def caminho_completo(self):
        if self.pai:
            return f"{self.pai.caminho_completo} > {self.estilo}"
        return self.estilo

    @property
    def is_raiz(self):
        return self.pai is None

    @property
    def cor_fallback(self):
        if self.cor_destaque:
            return self.cor_destaque
        return '#' + hashlib.md5(self.estilo.encode()).hexdigest()[:6]

    class Meta:
        verbose_name        = 'Gênero'
        verbose_name_plural = 'Gêneros'


class Artista(models.Model):
    nome          = models.CharField(max_length=255, verbose_name='Nome')
    slug          = models.SlugField(unique=True, max_length=280)
    foto          = StdImageField(
                        upload_to='artistas/', null=True, blank=True,
                        variations={'thumbnail': {'width': 400, 'height': 400}},
                        delete_orphans=True
                    )
    bio           = models.TextField(blank=True, null=True, verbose_name='Bio')
    nacionalidade = models.CharField(
                        max_length=50, choices=NACIONALIDADE,
                        blank=True, verbose_name='Nacionalidade'
                    )
    usuario       = models.ForeignKey(
                        Usuario, on_delete=models.DO_NOTHING,
                        null=True, blank=True,
                        verbose_name='Cadastrado por'
                    )
    criado        = models.DateTimeField(auto_now_add=True)
    atualizado    = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            slug_base  = slugify(self.nome)
            slug_unico = slug_base
            n = 1
            while Artista.objects.filter(slug=slug_unico).exclude(pk=self.pk).exists():
                slug_unico = f"{slug_base}-{n}"
                n += 1
            self.slug = slug_unico
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome

    @property
    def total_albuns(self):
        return self.albuns.filter(status=True).count()

    @property
    def cor_fallback(self):
        return '#' + hashlib.md5(self.nome.encode()).hexdigest()[:6]

    @property
    def imagem_exibicao(self):
        return self.foto.url if self.foto else None

    class Meta:
        verbose_name = 'Artista'
        ordering     = ['nome']


class Album(models.Model):
    nome_album     = models.CharField(verbose_name='Álbum', max_length=200)
    slug           = models.SlugField(unique=True, max_length=250)
    capa           = StdImageField(
                         upload_to='capa/album',
                         variations={'thumbnail': {'width': 400, 'height': 400}},
                         null=True, blank=True, delete_orphans=True
                     )
    descricao      = models.TextField(blank=True, null=True, verbose_name='Descrição')
    usuario        = models.ForeignKey(
                         Usuario, on_delete=models.DO_NOTHING,
                         verbose_name='Usuário'
                     )
    artista        = models.ForeignKey(
                         Artista, on_delete=models.DO_NOTHING,
                         related_name='albuns', verbose_name='Artista'
                     )
    estilo         = models.ForeignKey(
                         Estilo, on_delete=models.DO_NOTHING,
                         verbose_name='Gênero'
                     )
    tags           = models.ManyToManyField(
                         Tag, blank=True,
                         related_name='albuns', verbose_name='Tags'
                     )
    ano_lancamento = models.PositiveIntegerField(
                         null=True, blank=True,
                         verbose_name='Ano de Lançamento'
                     )
    status         = models.BooleanField(verbose_name='Status', default=True)
    criado         = models.DateTimeField(auto_now_add=True)
    atualizado     = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            slug_base  = slugify(self.nome_album)
            slug_unico = slug_base
            n = 1
            while Album.objects.filter(slug=slug_unico).exclude(pk=self.pk).exists():
                slug_unico = f"{slug_base}-{n}"
                n += 1
            self.slug = slug_unico
        super().save(*args, **kwargs)

    def clean(self):
        ano_atual = datetime.now().year
        if self.ano_lancamento:
            if self.ano_lancamento < 1900 or self.ano_lancamento > ano_atual:
                raise ValidationError({
                    'ano_lancamento': f'Ano deve estar entre 1900 e {ano_atual}.'
                })

    def __str__(self):
        return self.nome_album

    @property
    def imagem_exibicao(self):
        return self.capa.url if self.capa else None

    @property
    def cor_fallback(self):
        return '#' + hashlib.md5(self.nome_album.encode()).hexdigest()[:6]

    @property
    def total_faixas(self):
        return self.musica_album.filter(status=True).count()

    @property
    def duracao_total(self):
        duracoes = self.musica_album.filter(
            status=True, duracao__isnull=False
        ).values_list('duracao', flat=True)
        return sum(duracoes, timedelta())

    class Meta:
        verbose_name        = 'Álbum'
        verbose_name_plural = 'Álbuns'


class Musica(models.Model):
    musica          = models.CharField(verbose_name='Música', max_length=200)
    slug            = models.SlugField(max_length=250, blank=True)
    arquivo_musical = models.FileField(
                          upload_to='arquivos/musicas',
                          verbose_name='Upload Arquivo'
                      )
    album           = models.ForeignKey(
                          Album, on_delete=models.CASCADE,
                          related_name='musica_album'
                      )
    numero_faixa    = models.PositiveIntegerField(default=1, verbose_name='Nº Faixa')
    duracao         = models.DurationField(null=True, blank=True, verbose_name='Duração')
    letra           = models.TextField(blank=True, null=True, verbose_name='Letra')
    total_reprod    = models.PositiveIntegerField(default=0, verbose_name='Reproduções')
    tags            = models.ManyToManyField(
                          Tag, blank=True,
                          related_name='musicas', verbose_name='Tags'
                      )
    status          = models.BooleanField(verbose_name='Status', default=True)
    criado          = models.DateTimeField(auto_now_add=True)
    atualizado      = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.musica)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.musica

    @property
    def duracao_formatada(self):
        if not self.duracao:
            return '--:--'
        total = int(self.duracao.total_seconds())
        return f"{total // 60}:{total % 60:02d}"

    @property
    def artista(self):
        return self.album.artista

    class Meta:
        verbose_name        = 'Música'
        verbose_name_plural = 'Músicas'
        ordering            = ['album', 'numero_faixa']
        unique_together     = ['album', 'numero_faixa']


class HistoricoReproducao(models.Model):
    usuario          = models.ForeignKey(
                           Usuario, on_delete=models.CASCADE,
                           related_name='historico', verbose_name='Usuário'
                       )
    musica           = models.ForeignKey(
                           Musica, on_delete=models.CASCADE,
                           related_name='historico', verbose_name='Música'
                       )
    posicao_segundos = models.PositiveIntegerField(default=0, verbose_name='Posição (seg)')
    ultima_reprod    = models.DateTimeField(auto_now=True, verbose_name='Última Reprodução')
    total_reprod     = models.PositiveIntegerField(default=1, verbose_name='Total Reproduções')
    concluida        = models.BooleanField(default=False, verbose_name='Concluída')

    class Meta:
        unique_together     = ['usuario', 'musica']
        ordering            = ['-ultima_reprod']
        verbose_name        = 'Histórico de Reprodução'
        verbose_name_plural = 'Histórico de Reproduções'
        indexes             = [models.Index(fields=['ultima_reprod'])]

    def __str__(self):
        return f"{self.usuario} — {self.musica}"


class CurtidaMusica(models.Model):
    usuario = models.ForeignKey(
                  Usuario, on_delete=models.CASCADE,
                  related_name='curtidas', verbose_name='Usuário'
              )
    musica  = models.ForeignKey(
                  Musica, on_delete=models.CASCADE,
                  related_name='curtidas', verbose_name='Música'
              )
    criado  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together     = ['usuario', 'musica']
        ordering            = ['-criado']
        verbose_name        = 'Curtida'
        verbose_name_plural = 'Curtidas'

    def __str__(self):
        return f"{self.usuario} curtiu {self.musica}"


class EstadoPlayer(models.Model):
    MODO_REPETICAO = [
        ('none', 'Sem repetição'),
        ('one',  'Repetir faixa atual'),
        ('all',  'Repetir tudo'),
    ]

    usuario          = models.OneToOneField(
                           Usuario, on_delete=models.CASCADE,
                           related_name='estado_player', verbose_name='Usuário'
                       )
    musica_atual     = models.ForeignKey(
                           Musica, on_delete=models.SET_NULL,
                           null=True, blank=True, verbose_name='Música Atual'
                       )
    posicao_segundos = models.PositiveIntegerField(default=0, verbose_name='Posição (seg)')
    volume           = models.FloatField(default=1.0, verbose_name='Volume')
    modo_repeticao   = models.CharField(
                           max_length=4, choices=MODO_REPETICAO,
                           default='none', verbose_name='Modo Repetição'
                       )
    modo_aleatorio   = models.BooleanField(default=False, verbose_name='Aleatório')
    atualizado       = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Estado do Player'

    def __str__(self):
        return f"Player de {self.usuario}"


class Download(models.Model):
    usuario       = models.ForeignKey(
                        Usuario, on_delete=models.CASCADE,
                        related_name='downloads', verbose_name='Usuário'
                    )
    musica        = models.ForeignKey(
                        Musica, on_delete=models.CASCADE,
                        related_name='downloads', verbose_name='Música'
                    )
    data_download = models.DateTimeField(auto_now_add=True, verbose_name='Data do Download')
    sincronizado  = models.BooleanField(default=False, verbose_name='Sincronizado Offline')

    class Meta:
        unique_together     = ['usuario', 'musica']
        ordering            = ['-data_download']
        verbose_name        = 'Download'
        verbose_name_plural = 'Downloads'

    def __str__(self):
        return f"{self.usuario} — {self.musica}"


class FilaReproducao(models.Model):
    usuario       = models.ForeignKey(
                        Usuario, on_delete=models.CASCADE,
                        related_name='fila', verbose_name='Usuário'
                    )
    musica        = models.ForeignKey(
                        Musica, on_delete=models.CASCADE,
                        related_name='na_fila', verbose_name='Música'
                    )
    ordem         = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    adicionado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering            = ['ordem']
        unique_together     = ['usuario', 'musica']
        verbose_name        = 'Fila de Reprodução'
        verbose_name_plural = 'Fila de Reprodução'

    def __str__(self):
        return f"Fila {self.usuario}: #{self.ordem} — {self.musica}"


# ─── Sessão 3 — Organização pessoal ──────────────────────────────────────────

class Playlist(models.Model):
    nome       = models.CharField(max_length=200, verbose_name='Nome')
    descricao  = models.TextField(blank=True, null=True, verbose_name='Descrição')
    usuario    = models.ForeignKey(
                     Usuario, on_delete=models.CASCADE,
                     related_name='playlists', verbose_name='Usuário'
                 )
    imagem     = StdImageField(
                     upload_to='playlists/', null=True, blank=True,
                     variations={'thumbnail': {'width': 300, 'height': 300}},
                     delete_orphans=True
                 )
    publica    = models.BooleanField(default=False, verbose_name='Pública')
    criado     = models.DateTimeField(auto_now_add=True)
    atualizado = models.DateTimeField(auto_now=True)

    @property
    def total_faixas(self):
        return self.itens.count()

    @property
    def duracao_total(self):
        duracoes = self.itens.filter(
            musica__duracao__isnull=False
        ).values_list('musica__duracao', flat=True)
        return sum(duracoes, timedelta())

    def __str__(self):
        return self.nome

    class Meta:
        ordering            = ['-atualizado']
        verbose_name        = 'Playlist'
        verbose_name_plural = 'Playlists'


class ItemPlaylist(models.Model):
    playlist      = models.ForeignKey(
                        Playlist, on_delete=models.CASCADE,
                        related_name='itens', verbose_name='Playlist'
                    )
    musica        = models.ForeignKey(
                        Musica, on_delete=models.CASCADE,
                        related_name='em_playlists', verbose_name='Música'
                    )
    ordem         = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    adicionado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.playlist} — #{self.ordem} {self.musica}"

    class Meta:
        ordering        = ['ordem']
        unique_together = ['playlist', 'musica']
        verbose_name    = 'Item de Playlist'


class Colecao(models.Model):
    nome       = models.CharField(max_length=200, verbose_name='Nome')
    descricao  = models.TextField(blank=True, null=True, verbose_name='Descrição')
    usuario    = models.ForeignKey(
                     Usuario, on_delete=models.CASCADE,
                     related_name='colecoes', verbose_name='Usuário'
                 )
    imagem     = StdImageField(
                     upload_to='colecoes/', null=True, blank=True,
                     variations={'thumbnail': {'width': 300, 'height': 300}},
                     delete_orphans=True
                 )
    publica    = models.BooleanField(default=False, verbose_name='Pública')
    criado     = models.DateTimeField(auto_now_add=True)
    atualizado = models.DateTimeField(auto_now=True)

    @property
    def total_itens(self):
        return self.itens.count()

    def __str__(self):
        return self.nome

    class Meta:
        ordering            = ['-atualizado']
        verbose_name        = 'Coleção'
        verbose_name_plural = 'Coleções'


class ItemColecao(models.Model):
    colecao       = models.ForeignKey(
                        Colecao, on_delete=models.CASCADE,
                        related_name='itens', verbose_name='Coleção'
                    )
    musica        = models.ForeignKey(
                        Musica, on_delete=models.CASCADE,
                        null=True, blank=True,
                        related_name='em_colecoes', verbose_name='Música'
                    )
    album         = models.ForeignKey(
                        Album, on_delete=models.CASCADE,
                        null=True, blank=True,
                        related_name='em_colecoes', verbose_name='Álbum'
                    )
    adicionado_em = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if not self.musica and not self.album:
            raise ValidationError('Item deve referenciar música ou álbum.')
        if self.musica and self.album:
            raise ValidationError('Item deve referenciar apenas música ou álbum, não ambos.')

    def __str__(self):
        return f"{self.colecao} — {self.musica or self.album}"

    class Meta:
        verbose_name = 'Item de Coleção'


class ListaFavoritos(models.Model):
    TIPO = [
        ('musicas', 'Músicas'),
        ('albuns',  'Álbuns'),
        ('mista',   'Mista'),
    ]

    nome       = models.CharField(max_length=200, verbose_name='Nome')
    usuario    = models.ForeignKey(
                     Usuario, on_delete=models.CASCADE,
                     related_name='listas_favoritos', verbose_name='Usuário'
                 )
    tipo       = models.CharField(
                     max_length=10, choices=TIPO,
                     default='mista', verbose_name='Tipo'
                 )
    publica    = models.BooleanField(default=False, verbose_name='Pública')
    criado     = models.DateTimeField(auto_now_add=True)
    atualizado = models.DateTimeField(auto_now=True)

    @property
    def total_itens(self):
        return self.itens.count()

    def __str__(self):
        return self.nome

    class Meta:
        ordering            = ['-atualizado']
        verbose_name        = 'Lista de Favoritos'
        verbose_name_plural = 'Listas de Favoritos'


class ItemListaFavoritos(models.Model):
    lista         = models.ForeignKey(
                        ListaFavoritos, on_delete=models.CASCADE,
                        related_name='itens', verbose_name='Lista'
                    )
    musica        = models.ForeignKey(
                        Musica, on_delete=models.CASCADE,
                        null=True, blank=True,
                        related_name='em_favoritos', verbose_name='Música'
                    )
    album         = models.ForeignKey(
                        Album, on_delete=models.CASCADE,
                        null=True, blank=True,
                        related_name='em_favoritos', verbose_name='Álbum'
                    )
    ordem         = models.PositiveIntegerField(default=0, verbose_name='Ordem')
    adicionado_em = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if not self.musica and not self.album:
            raise ValidationError('Item deve referenciar música ou álbum.')
        if self.musica and self.album:
            raise ValidationError('Item deve referenciar apenas música ou álbum, não ambos.')

    def __str__(self):
        return f"{self.lista} — {self.musica or self.album}"

    class Meta:
        ordering     = ['ordem', 'adicionado_em']
        verbose_name = 'Item de Lista de Favoritos'
