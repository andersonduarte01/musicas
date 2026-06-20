import unicodedata
from datetime import timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Case, Count, IntegerField, Max, Q, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView
from django.views.generic.edit import CreateView, FormView, UpdateView
from rest_framework import generics

from .forms import MusicaForm
from .models import (
    Album, Artista, Colecao, CurtidaMusica, Download, Estilo,
    HistoricoReproducao, ItemColecao, ItemPlaylist, ListaFavoritos,
    Musica, Playlist, Tag,
)
from .serializers import AlbumSerializer, EstiloSerializer, MusicaSerializer
from ..core.models import Usuario


# ─── Gêneros ─────────────────────────────────────────────────────────────────

class AddEstilo(CreateView):
    model = Estilo
    fields = ('estilo', 'pai', 'nacionalidade', 'descricao', 'imagem', 'cor_destaque')
    template_name = 'album/estilo_add.html'
    success_url = reverse_lazy('album:lista_estilos')


class ListaEstilos(ListView):
    model = Estilo
    template_name = 'album/lista_estilos.html'
    context_object_name = 'estilos'


# ─── Álbuns ───────────────────────────────────────────────────────────────────

class AddAlbum(LoginRequiredMixin, CreateView):
    model = Album
    fields = ('nome_album', 'capa', 'artista', 'estilo', 'descricao', 'ano_lancamento', 'tags')
    template_name = 'album/album_add.html'

    def form_valid(self, form):
        album = form.save(commit=False)
        album.usuario = Usuario.objects.get(pk=self.request.user.id)
        album.save()
        form.save_m2m()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('album:arquivos_musicais', kwargs={'album': self.object.id})


class EditarAlbumView(LoginRequiredMixin, UpdateView):
    model = Album
    fields = ('nome_album', 'capa', 'artista', 'estilo', 'descricao', 'ano_lancamento', 'tags')
    template_name = 'album/album_edit.html'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Album.objects.filter(usuario=self.request.user)

    def get_success_url(self):
        return reverse('album:album_detail', kwargs={'slug': self.object.slug})


class AddArtistaView(LoginRequiredMixin, CreateView):
    model = Artista
    fields = ('nome', 'foto', 'bio', 'nacionalidade')
    template_name = 'album/artista_add.html'

    def form_valid(self, form):
        artista = form.save(commit=False)
        artista.usuario = self.request.user
        artista.save()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('album:artista_detail', kwargs={'slug': self.object.slug})


class EditarArtistaView(LoginRequiredMixin, UpdateView):
    model = Artista
    fields = ('nome', 'foto', 'bio', 'nacionalidade')
    template_name = 'album/artista_edit.html'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Artista.objects.filter(usuario=self.request.user)

    def get_success_url(self):
        return reverse('album:artista_detail', kwargs={'slug': self.object.slug})


class ListaAlbuns(ListView):
    model = Album
    template_name = 'album/lista_albuns.html'
    context_object_name = 'albuns'
    paginate_by = 24

    def get_queryset(self):
        return Album.objects.filter(status=True).select_related('artista', 'estilo').order_by('-atualizado')


class AlbumDetailView(DetailView):
    model = Album
    template_name = 'album/album_detail.html'
    context_object_name = 'album'

    def get_queryset(self):
        return Album.objects.filter(status=True).select_related('artista', 'estilo').prefetch_related('tags')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        album = self.object
        context['musicas'] = Musica.objects.filter(album=album, status=True).prefetch_related('tags')
        context['outros_albuns'] = (Album.objects
                                    .filter(artista=album.artista, status=True)
                                    .exclude(pk=album.pk)
                                    .order_by('-ano_lancamento')[:5])
        if self.request.user.is_authenticated:
            from .models import CurtidaMusica
            curtidas_ids = set(
                CurtidaMusica.objects.filter(usuario=self.request.user, musica__album=album)
                .values_list('musica_id', flat=True)
            )
            context['curtidas_ids'] = curtidas_ids
        return context


# ─── Artistas ─────────────────────────────────────────────────────────────────

class ArtistaDetailView(DetailView):
    model = Artista
    template_name = 'album/artista_detail.html'
    context_object_name = 'artista'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        artista = self.object
        context['albuns'] = (Album.objects
                             .filter(artista=artista, status=True)
                             .select_related('estilo')
                             .order_by('-ano_lancamento'))
        context['top_musicas'] = (Musica.objects
                                  .filter(album__artista=artista, status=True)
                                  .select_related('album')
                                  .order_by('-total_reprod')[:5])
        return context


# ─── Músicas (upload) ─────────────────────────────────────────────────────────

class MusicaView(FormView):
    form_class = MusicaForm
    template_name = 'album/add_musica.html'

    def get_success_url(self):
        return reverse('album:musicas', kwargs={'album': self.kwargs['album']})

    def post(self, request, *args, **kwargs):
        form_class = self.get_form_class()
        form = self.get_form(form_class)
        if form.is_valid():
            return self.form_valid(form)
        return self.form_invalid(form)

    def form_valid(self, form):
        files = form.cleaned_data['arquivo_musical']
        album = Album.objects.get(id=self.kwargs['album'])
        ultima_faixa = Musica.objects.filter(album=album).aggregate(m=Max('numero_faixa'))['m'] or 0
        for i, file in enumerate(files, start=ultima_faixa + 1):
            titulo_musica = f'{file}'.replace('.mp3', '')
            nome_ascii = unicodedata.normalize('NFD', f'{file}').encode('ascii', 'ignore').decode('utf-8')
            file.name = nome_ascii
            Musica.objects.create(musica=titulo_musica, arquivo_musical=file, album=album, numero_faixa=i)
        return super().form_valid(form)


class MusicasLista(ListView):
    model = Musica
    template_name = 'album/musicas.html'
    context_object_name = 'musicas'

    def get_queryset(self):
        return Musica.objects.filter(album_id=self.kwargs['album'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['album'] = get_object_or_404(Album, pk=self.kwargs['album'])
        return context


# ─── Navegação por gênero ─────────────────────────────────────────────────────

class Nacionalidade(ListView):
    model = Album
    template_name = 'album/generos.html'
    context_object_name = 'albuns'

    def get_queryset(self):
        generos = Estilo.objects.filter(nacionalidade=self.kwargs['nacionalidade'])
        return Album.objects.filter(estilo__in=generos).order_by('-atualizado')


class Genero(ListView):
    model = Album
    template_name = 'album/generos_especificos.html'
    context_object_name = 'albuns'

    def get_queryset(self):
        generos = Estilo.objects.filter(estilo=self.kwargs['estilo'])
        return Album.objects.filter(estilo__in=generos).order_by('-atualizado')


# ─── Novas páginas de navegação ───────────────────────────────────────────────

class ExplorarView(TemplateView):
    template_name = 'album/explorar.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['estilos'] = Estilo.objects.filter(pai__isnull=True).annotate(
            total=Count('album')
        ).order_by('-total')[:12]
        context['artistas_destaque'] = Artista.objects.annotate(
            total=Count('albuns')
        ).order_by('-total')[:8]
        context['albuns_recentes'] = (Album.objects
                                      .filter(status=True)
                                      .select_related('artista')
                                      .order_by('-criado')[:8])
        context['tags_populares'] = Tag.objects.annotate(
            total=Count('musicas')
        ).order_by('-total')[:20]
        return context


class BuscaView(TemplateView):
    template_name = 'album/busca.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()
        context['query'] = q
        if len(q) >= 2:
            def rank(field):
                return Case(
                    When(**{f'{field}__iexact': q},      then=Value(0)),
                    When(**{f'{field}__istartswith': q}, then=Value(1)),
                    default=Value(2),
                    output_field=IntegerField(),
                )
            context['musicas'] = (Musica.objects
                                  .filter(Q(musica__iexact=q) | Q(musica__istartswith=q) | Q(musica__icontains=q), status=True)
                                  .select_related('album__artista')
                                  .annotate(_r=rank('musica'))
                                  .order_by('_r', 'musica')
                                  .distinct()[:10])
            context['artistas'] = (Artista.objects
                                   .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q))
                                   .annotate(_r=rank('nome'))
                                   .order_by('_r', 'nome')
                                   .distinct()[:6])
            context['albuns'] = (Album.objects
                                 .filter(Q(nome_album__iexact=q) | Q(nome_album__istartswith=q) | Q(nome_album__icontains=q), status=True)
                                 .select_related('artista')
                                 .annotate(_r=rank('nome_album'))
                                 .order_by('_r', 'nome_album')
                                 .distinct()[:8])
            context['colecoes'] = (Colecao.objects
                                   .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q), publica=True)
                                   .annotate(_r=rank('nome'))
                                   .order_by('_r', 'nome')
                                   .distinct()[:6])
        return context


class BibliotecaView(LoginRequiredMixin, TemplateView):
    template_name = 'album/biblioteca.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['playlists'] = Playlist.objects.filter(usuario=user).order_by('-atualizado')
        context['colecoes']  = Colecao.objects.filter(usuario=user).order_by('-atualizado')
        context['historico'] = (user.historico
                                .select_related('musica__album__artista')
                                .order_by('-ultima_reprod')[:50])
        context['downloads'] = (Download.objects
                                .filter(usuario=user)
                                .select_related('musica__album__artista')
                                .order_by('-data_download')[:50])
        return context


class FavoritosView(LoginRequiredMixin, TemplateView):
    template_name = 'album/favoritos.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['curtidas'] = (user.curtidas
                               .select_related('musica__album__artista')
                               .order_by('-criado')[:50])
        from .models import ListaFavoritos
        context['listas'] = ListaFavoritos.objects.filter(usuario=user).order_by('-atualizado')
        return context


class PerfilView(LoginRequiredMixin, TemplateView):
    template_name = 'album/perfil.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = self.kwargs.get('pk')
        perfil = get_object_or_404(Usuario, pk=pk) if pk else self.request.user
        context['perfil'] = perfil

        from django.db.models import Sum

        historicos = HistoricoReproducao.objects.filter(usuario=perfil).select_related(
            'musica__album__artista', 'musica__album__estilo'
        )

        # Estatísticas
        context['total_musicas_ouvidas'] = historicos.count()
        context['total_curtidas']        = CurtidaMusica.objects.filter(usuario=perfil).count()
        context['total_downloads']       = Download.objects.filter(usuario=perfil).count()
        context['total_playlists']       = perfil.playlists.count()
        context['total_colecoes']        = perfil.colecoes.count()

        # Artista mais ouvido
        top_artista = (historicos.values('musica__album__artista_id', 'musica__album__artista__nome')
                       .annotate(total=Count('id')).order_by('-total').first())
        context['artista_mais_ouvido'] = top_artista

        # Gênero favorito
        top_genero = (historicos.values('musica__album__estilo__estilo')
                      .annotate(total=Count('id')).order_by('-total').first())
        context['genero_favorito'] = top_genero

        # Dados das abas
        context['playlists'] = perfil.playlists.order_by('-atualizado')[:12]
        context['curtidas']  = (CurtidaMusica.objects.filter(usuario=perfil)
                                .select_related('musica__album__artista').order_by('-criado')[:20])
        context['downloads'] = (Download.objects.filter(usuario=perfil)
                                .select_related('musica__album__artista').order_by('-data_download')[:20])
        context['historico_recente'] = historicos.order_by('-ultima_reprod')[:20]

        context['colecoes'] = Colecao.objects.filter(usuario=perfil).order_by('-atualizado')[:12]

        context['abas'] = [
            ('geral',     'Visão Geral'),
            ('historico', 'Histórico'),
            ('curtidas',  'Curtidas'),
            ('downloads', 'Downloads'),
            ('playlists', 'Playlists'),
            ('colecoes',  'Coleções'),
        ]

        return context


# ─── Tags ─────────────────────────────────────────────────────────────────────

class TagListView(TemplateView):
    template_name = 'album/tags.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tags'] = Tag.objects.annotate(
            total_musicas=Count('musicas'),
            total_albuns=Count('albuns'),
        ).order_by('-total_musicas')
        return context


class TagDetailView(TemplateView):
    template_name = 'album/tag_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tag = get_object_or_404(Tag, slug=kwargs['slug'])
        context['tag'] = tag
        context['musicas'] = (Musica.objects.filter(tags=tag, status=True)
                              .select_related('album__artista').order_by('-total_reprod')[:30])
        context['albuns']  = (Album.objects.filter(tags=tag, status=True)
                              .select_related('artista').order_by('-criado')[:12])
        return context


# ─── Modo TV ──────────────────────────────────────────────────────────────────

class TVView(TemplateView):
    template_name = 'tv/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['albuns_recentes'] = (Album.objects.filter(status=True)
                                      .select_related('artista').order_by('-criado')[:12])
        return context


class TVAlbumView(TemplateView):
    template_name = 'tv/album.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        album = get_object_or_404(Album, slug=kwargs['slug'], status=True)
        context['album']  = album
        context['musicas'] = Musica.objects.filter(album=album, status=True).prefetch_related('tags')
        return context


# ─── Trending / Em Alta ───────────────────────────────────────────────────────

class TrendingView(TemplateView):
    template_name = 'album/em_alta.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dias = int(self.request.GET.get('dias', 7))
        dias = max(1, min(dias, 30))
        context['dias_ativo'] = dias

        desde = timezone.now() - timedelta(days=dias)

        top_ids = (HistoricoReproducao.objects
                   .filter(ultima_reprod__gte=desde)
                   .values('musica_id')
                   .annotate(total=Count('id'))
                   .order_by('-total')[:20])
        musica_ids = [r['musica_id'] for r in top_ids]
        totais     = {r['musica_id']: r['total'] for r in top_ids}
        musicas_qs = (Musica.objects.filter(pk__in=musica_ids, status=True)
                      .select_related('album__artista'))
        context['musicas'] = sorted(musicas_qs, key=lambda m: musica_ids.index(m.pk) if m.pk in musica_ids else 99)
        context['totais']  = totais

        top_artistas = (HistoricoReproducao.objects
                        .filter(ultima_reprod__gte=desde)
                        .values('musica__album__artista_id')
                        .annotate(total=Count('id'))
                        .order_by('-total')[:8])
        artista_ids = [r['musica__album__artista_id'] for r in top_artistas]
        artistas_qs = Artista.objects.filter(pk__in=artista_ids)
        context['artistas'] = sorted(artistas_qs, key=lambda a: artista_ids.index(a.pk) if a.pk in artista_ids else 99)

        top_album_rows = (HistoricoReproducao.objects
                          .filter(ultima_reprod__gte=desde)
                          .values('musica__album_id')
                          .annotate(total=Count('id'))
                          .order_by('-total')[:8])
        album_ids  = [r['musica__album_id'] for r in top_album_rows]
        albuns_qs  = Album.objects.filter(pk__in=album_ids, status=True).select_related('artista')
        context['top_albuns'] = sorted(albuns_qs, key=lambda a: album_ids.index(a.pk) if a.pk in album_ids else 99)

        context['albuns_recentes'] = (Album.objects
                                      .filter(status=True)
                                      .select_related('artista')
                                      .order_by('-criado')[:12])
        context['dias_opcoes'] = [(7, '7 dias'), (14, '14 dias'), (30, '30 dias')]
        return context


# ─── Playlist detail ──────────────────────────────────────────────────────────

class PlaylistDetailView(LoginRequiredMixin, TemplateView):
    template_name = 'album/playlist_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = kwargs['pk']
        playlist = get_object_or_404(Playlist, pk=pk)
        if not playlist.publica and playlist.usuario != self.request.user:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        context['playlist'] = playlist
        context['itens'] = (playlist.itens
                            .select_related('musica__album__artista')
                            .order_by('ordem'))
        context['is_owner'] = playlist.usuario == self.request.user
        return context


# ─── Coleção detail ───────────────────────────────────────────────────────────

class ColecaoDetailView(LoginRequiredMixin, TemplateView):
    template_name = 'album/colecao_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = kwargs['pk']
        colecao = get_object_or_404(Colecao, pk=pk)
        if not colecao.publica and colecao.usuario != self.request.user:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        context['colecao'] = colecao
        context['itens'] = colecao.itens.select_related(
            'musica__album__artista', 'album__artista'
        ).order_by('adicionado_em')
        context['is_owner'] = colecao.usuario == self.request.user
        return context


# ─── Lista Favoritos detail ───────────────────────────────────────────────────

class ListaFavoritosDetailView(LoginRequiredMixin, TemplateView):
    template_name = 'album/lista_favoritos_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = kwargs['pk']
        lista = get_object_or_404(ListaFavoritos, pk=pk)
        if not lista.publica and lista.usuario != self.request.user:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        context['lista'] = lista
        context['itens'] = lista.itens.select_related(
            'musica__album__artista', 'album__artista'
        ).order_by('adicionado_em')
        context['is_owner'] = lista.usuario == self.request.user
        return context


# ─── QR Code ─────────────────────────────────────────────────────────────────

class QRCodeView(TemplateView):
    """GET /qr/<tipo>/<slug_ou_id>/ — gera e retorna PNG do QR code."""

    def get(self, request, tipo, ref, *args, **kwargs):
        from django.http import HttpResponse, Http404
        from django.core.cache import cache
        import io

        try:
            import qrcode
            import qrcode.image.svg
        except ImportError:
            raise Http404("qrcode não instalado.")

        TIPOS = {
            'album':    ('album:album_detail',   'slug'),
            'artista':  ('album:artista_detail', 'slug'),
            'playlist': ('album:playlist_detail','pk'),
            'colecao':  ('album:colecao_detail', 'pk'),
        }
        if tipo not in TIPOS:
            raise Http404("Tipo inválido.")

        cache_key = f'qr_{tipo}_{ref}'
        png = cache.get(cache_key)

        if not png:
            view_name, kwarg_name = TIPOS[tipo]
            url = request.build_absolute_uri(
                reverse(view_name, kwargs={kwarg_name: ref})
            )
            img = qrcode.make(url)
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            png = buf.getvalue()
            cache.set(cache_key, png, 86400)  # 24h

        return HttpResponse(png, content_type='image/png')


# ─── API legada (manter compatibilidade) ──────────────────────────────────────

class EstilosApiView(generics.ListCreateAPIView):
    queryset = Estilo.objects.all()
    serializer_class = EstiloSerializer


class EstiloApiView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Estilo.objects.all()
    serializer_class = EstiloSerializer


class AlbunsApiView(generics.ListCreateAPIView):
    queryset = Album.objects.all()
    serializer_class = AlbumSerializer


class AlbunsEstiloApiView(generics.ListCreateAPIView):
    serializer_class = AlbumSerializer

    def get_queryset(self):
        return Album.objects.filter(estilo_id=self.kwargs['pk'])


class AlbumApiView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Album.objects.all()
    serializer_class = AlbumSerializer


class MusicasApiView(generics.ListCreateAPIView):
    queryset = Musica.objects.all()
    serializer_class = MusicaSerializer


class MusicaApiView(generics.ListCreateAPIView):
    serializer_class = MusicaSerializer

    def get_queryset(self):
        return Musica.objects.filter(album_id=self.kwargs['pk'])


# ─── Explorar sub-rotas ───────────────────────────────────────────────────────

class ExplorarGeneroDetailView(TemplateView):
    template_name = 'album/generos_especificos.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        estilo = get_object_or_404(Estilo, slug=kwargs['slug'])
        context['estilo']     = estilo
        context['subgeneros'] = estilo.subgeneros.annotate(
            total=Count('album')
        ).order_by('estilo')
        context['albuns'] = (Album.objects
                             .filter(estilo=estilo, status=True)
                             .select_related('artista')
                             .order_by('-ano_lancamento', '-criado'))
        return context


class ExplorarArtistasView(TemplateView):
    template_name = 'album/explorar_artistas.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['artistas'] = (Artista.objects
                               .annotate(total=Count('albuns'))
                               .order_by('nome'))
        return context


class ExplorarNovidadesView(TemplateView):
    template_name = 'album/explorar_novidades.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['albuns'] = (Album.objects
                             .filter(status=True)
                             .select_related('artista')
                             .order_by('-criado', '-ano_lancamento'))
        return context


class RadioView(LoginRequiredMixin, TemplateView):
    template_name = 'album/radio.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tipo'] = kwargs['tipo']
        context['ref']  = kwargs['ref']
        return context
