from django.core.cache import cache
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Max, Q, Sum, Value, When
from django.utils import timezone
from datetime import timedelta

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Album, Artista, Colecao, CurtidaMusica, Download, EstadoPlayer,
    Estilo, FilaReproducao, HistoricoReproducao, ItemColecao,
    ItemListaFavoritos, ItemPlaylist, ListaFavoritos, Musica,
    Playlist, Tag,
)
from .permissions import IsCreatorOrAbove, IsOwnerOrModerator
from .serializers import (
    AlbumSerializer, ArtistaSerializer, ColecaoSerializer,
    CurtidaMusicaSerializer, DownloadSerializer, EstadoPlayerSerializer,
    EstiloSerializer, FilaReproducaoSerializer, HistoricoReproducaoSerializer,
    ItemColecaoSerializer, ItemListaFavoritosSerializer, ItemPlaylistSerializer,
    ListaFavoritosSerializer, MusicaSerializer, PlaylistSerializer, TagSerializer,
)


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsCreatorOrAbove]
    lookup_field = 'slug'


class EstiloViewSet(viewsets.ModelViewSet):
    queryset = Estilo.objects.select_related('pai').all()
    serializer_class = EstiloSerializer
    permission_classes = [IsCreatorOrAbove]
    lookup_field = 'slug'


class ArtistaViewSet(viewsets.ModelViewSet):
    queryset = Artista.objects.all()
    serializer_class = ArtistaSerializer
    permission_classes = [IsCreatorOrAbove]
    lookup_field = 'slug'

    @action(detail=True, methods=['get'])
    def albuns(self, request, slug=None):
        artista = self.get_object()
        qs = Album.objects.filter(artista=artista, status=True).select_related('estilo')
        return Response(AlbumSerializer(qs, many=True, context={'request': request}).data)


class AlbumViewSet(viewsets.ModelViewSet):
    queryset = (Album.objects
                .select_related('artista', 'estilo')
                .prefetch_related('tags')
                .filter(status=True))
    serializer_class = AlbumSerializer
    permission_classes = [IsCreatorOrAbove, IsOwnerOrModerator]
    lookup_field = 'slug'

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    @action(detail=True, methods=['get'])
    def musicas(self, request, slug=None):
        album = self.get_object()
        qs = Musica.objects.filter(album=album, status=True).prefetch_related('tags')
        return Response(MusicaSerializer(qs, many=True, context={'request': request}).data)


class MusicaViewSet(viewsets.ModelViewSet):
    queryset = Musica.objects.select_related('album__artista').filter(status=True)
    serializer_class = MusicaSerializer
    permission_classes = [IsCreatorOrAbove, IsOwnerOrModerator]
    lookup_field = 'slug'


# ─── Histórico ───────────────────────────────────────────────────────────────

class HistoricoReproducaoViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HistoricoReproducaoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (HistoricoReproducao.objects
                .filter(usuario=self.request.user)
                .select_related('musica__album__artista'))


class HistoricoUpdateView(APIView):
    """PATCH /api/historico/<musica_id>/ — upsert do progresso de reprodução."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, musica_id):
        try:
            musica = Musica.objects.get(pk=musica_id, status=True)
        except Musica.DoesNotExist:
            return Response({'detail': 'Música não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        historico, created = HistoricoReproducao.objects.get_or_create(
            usuario=request.user,
            musica=musica,
        )
        serializer = HistoricoReproducaoSerializer(
            historico, data=request.data, partial=True, context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        concluida = request.data.get('concluida', False)
        if not created and concluida and not historico.concluida:
            serializer.validated_data['total_reprod'] = historico.total_reprod + 1

        serializer.save()
        http_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(serializer.data, status=http_status)


# ─── Curtidas ────────────────────────────────────────────────────────────────

class CurtidaMusicaViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CurtidaMusicaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (CurtidaMusica.objects
                .filter(usuario=self.request.user)
                .select_related('musica__album__artista'))


class CurtidaToggleView(APIView):
    """GET /POST /DELETE /api/curtidas/<musica_id>/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, musica_id):
        curtiu = CurtidaMusica.objects.filter(usuario=request.user, musica_id=musica_id).exists()
        return Response({'curtiu': curtiu})

    def post(self, request, musica_id):
        try:
            musica = Musica.objects.get(pk=musica_id, status=True)
        except Musica.DoesNotExist:
            return Response({'detail': 'Música não encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        _, created = CurtidaMusica.objects.get_or_create(usuario=request.user, musica=musica)
        http_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response({'curtiu': True}, status=http_status)

    def delete(self, request, musica_id):
        CurtidaMusica.objects.filter(usuario=request.user, musica_id=musica_id).delete()
        return Response({'curtiu': False})


# ─── Estado do Player ────────────────────────────────────────────────────────

class EstadoPlayerView(APIView):
    """GET /PATCH /api/player/estado/ — singleton por usuário."""
    permission_classes = [IsAuthenticated]

    def _get_estado(self, user):
        estado, _ = EstadoPlayer.objects.get_or_create(usuario=user)
        return estado

    def get(self, request):
        return Response(EstadoPlayerSerializer(self._get_estado(request.user)).data)

    def patch(self, request):
        estado = self._get_estado(request.user)
        serializer = EstadoPlayerSerializer(estado, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


# ─── Downloads ───────────────────────────────────────────────────────────────

class DownloadViewSet(viewsets.ModelViewSet):
    serializer_class = DownloadSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'patch', 'head', 'options']

    def get_queryset(self):
        return (Download.objects
                .filter(usuario=self.request.user)
                .select_related('musica__album__artista'))

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    @action(detail=True, methods=['patch'], url_path='sincronizar')
    def sincronizar(self, request, pk=None):
        download = self.get_object()
        download.sincronizado = True
        download.save(update_fields=['sincronizado'])
        return Response({'sincronizado': True})


class DownloadArquivoView(APIView):
    """GET /api/downloads/<musica_id>/arquivo/ — registra download e redireciona ao arquivo.
    Com ?cache=1 retorna JSON {url, download_id} para o service worker cachear o áudio."""
    permission_classes = [IsAuthenticated]

    def get(self, request, musica_id):
        from django.http import HttpResponseRedirect
        musica = Musica.objects.filter(pk=musica_id, status=True).first()
        if not musica:
            return Response({'detail': 'Não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        download, _ = Download.objects.get_or_create(usuario=request.user, musica=musica)
        if request.query_params.get('cache') == '1':
            return Response({'url': musica.arquivo_musical.url, 'download_id': download.pk})
        return HttpResponseRedirect(musica.arquivo_musical.url)


# ─── Fila de Reprodução ──────────────────────────────────────────────────────

class FilaReproducaoViewSet(viewsets.ModelViewSet):
    serializer_class = FilaReproducaoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        return (FilaReproducao.objects
                .filter(usuario=self.request.user)
                .select_related('musica__album__artista'))

    def perform_create(self, serializer):
        usuario = self.request.user
        proxima = (FilaReproducao.objects.filter(usuario=usuario)
                   .aggregate(m=Max('ordem'))['m'] or 0) + 1
        serializer.save(usuario=usuario, ordem=proxima)

    @action(detail=False, methods=['delete'])
    def limpar(self, request):
        FilaReproducao.objects.filter(usuario=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['patch'])
    def ordem(self, request):
        """Recebe lista [{id, ordem}] e reordena a fila."""
        itens = request.data if isinstance(request.data, list) else []
        with transaction.atomic():
            for item in itens:
                FilaReproducao.objects.filter(
                    pk=item.get('id'), usuario=request.user
                ).update(ordem=item.get('ordem', 0))
        return Response({'status': 'ok'})

    @action(detail=False, methods=['post'])
    def salvar_playlist(self, request):
        """Salva a fila atual como nova Playlist."""
        nome = request.data.get('nome', 'Nova Playlist')
        fila = FilaReproducao.objects.filter(usuario=request.user).select_related('musica')
        if not fila.exists():
            return Response({'detail': 'Fila vazia.'}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            playlist = Playlist.objects.create(usuario=request.user, nome=nome)
            ItemPlaylist.objects.bulk_create([
                ItemPlaylist(playlist=playlist, musica=item.musica, ordem=item.ordem)
                for item in fila
            ])
        return Response(
            PlaylistSerializer(playlist, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


# ─── Playlists ───────────────────────────────────────────────────────────────

class PlaylistViewSet(viewsets.ModelViewSet):
    serializer_class = PlaylistSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_queryset(self):
        u = self.request.user
        return Playlist.objects.filter(Q(usuario=u) | Q(publica=True)).select_related('usuario')

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class ItemPlaylistViewSet(viewsets.ModelViewSet):
    serializer_class = ItemPlaylistSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'patch', 'head', 'options']

    def get_queryset(self):
        return (ItemPlaylist.objects
                .filter(playlist__usuario=self.request.user)
                .select_related('musica__album__artista'))


# ─── Coleções ────────────────────────────────────────────────────────────────

class ColecaoViewSet(viewsets.ModelViewSet):
    serializer_class = ColecaoSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_queryset(self):
        u = self.request.user
        return Colecao.objects.filter(Q(usuario=u) | Q(publica=True)).select_related('usuario')

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class ItemColecaoViewSet(viewsets.ModelViewSet):
    serializer_class = ItemColecaoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        return (ItemColecao.objects
                .filter(colecao__usuario=self.request.user)
                .select_related('musica__album__artista', 'album__artista'))


# ─── Listas de Favoritos ─────────────────────────────────────────────────────

class ListaFavoritosViewSet(viewsets.ModelViewSet):
    serializer_class = ListaFavoritosSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_queryset(self):
        u = self.request.user
        return ListaFavoritos.objects.filter(Q(usuario=u) | Q(publica=True)).select_related('usuario')

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class ItemListaFavoritosViewSet(viewsets.ModelViewSet):
    serializer_class = ItemListaFavoritosSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'patch', 'head', 'options']

    def get_queryset(self):
        return (ItemListaFavoritos.objects
                .filter(lista__usuario=self.request.user)
                .select_related('musica__album__artista', 'album__artista'))


# ─── Busca ───────────────────────────────────────────────────────────────────

def _rank(field, q):
    """Annotation que atribui 0=exato, 1=prefixo, 2=parcial para ordenação por relevância."""
    return Case(
        When(**{f'{field}__iexact': q},      then=Value(0)),
        When(**{f'{field}__istartswith': q}, then=Value(1)),
        default=Value(2),
        output_field=IntegerField(),
    )


class BuscaAPIView(APIView):
    """GET /api/busca/?q= — resultados agrupados por tipo, ordenados por relevância."""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if len(q) < 2:
            return Response({'detail': 'Mínimo 2 caracteres.'}, status=status.HTTP_400_BAD_REQUEST)

        N = 5
        ctx = {'request': request}

        musicas = (Musica.objects
                   .filter(Q(musica__iexact=q) | Q(musica__istartswith=q) | Q(musica__icontains=q), status=True)
                   .select_related('album__artista')
                   .annotate(_r=_rank('musica', q))
                   .order_by('_r', 'musica')
                   .distinct()[:N])

        artistas = (Artista.objects
                    .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q))
                    .annotate(_r=_rank('nome', q))
                    .order_by('_r', 'nome')
                    .distinct()[:N])

        albuns = (Album.objects
                  .filter(Q(nome_album__iexact=q) | Q(nome_album__istartswith=q) | Q(nome_album__icontains=q), status=True)
                  .select_related('artista')
                  .annotate(_r=_rank('nome_album', q))
                  .order_by('_r', 'nome_album')
                  .distinct()[:N])

        tags = (Tag.objects
                .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q))
                .annotate(_r=_rank('nome', q))
                .order_by('_r', 'nome')
                .distinct()[:N])

        playlists = (Playlist.objects
                     .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q), publica=True)
                     .annotate(_r=_rank('nome', q))
                     .order_by('_r', 'nome')
                     .distinct()[:N])

        colecoes = (Colecao.objects
                    .filter(Q(nome__iexact=q) | Q(nome__istartswith=q) | Q(nome__icontains=q), publica=True)
                    .annotate(_r=_rank('nome', q))
                    .order_by('_r', 'nome')
                    .distinct()[:N])

        return Response({
            'query':     q,
            'musicas':   MusicaSerializer(musicas, many=True, context=ctx).data,
            'artistas':  ArtistaSerializer(artistas, many=True, context=ctx).data,
            'albuns':    AlbumSerializer(albuns, many=True, context=ctx).data,
            'tags':      TagSerializer(tags, many=True, context=ctx).data,
            'playlists': PlaylistSerializer(playlists, many=True, context=ctx).data,
            'colecoes':  ColecaoSerializer(colecoes, many=True, context=ctx).data,
        })


# ─── Trending ────────────────────────────────────────────────────────────────

class TrendingAPIView(APIView):
    """GET /api/trending/?dias=7 — músicas e artistas mais ouvidos."""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        dias = max(1, min(int(request.query_params.get('dias', 7)), 30))
        cache_key = f'trending_{dias}d'
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)

        desde = timezone.now() - timedelta(days=dias)
        ctx = {'request': request}

        top_musicas = (HistoricoReproducao.objects
                       .filter(ultima_reprod__gte=desde)
                       .values('musica_id')
                       .annotate(total=Count('id'))
                       .order_by('-total')[:10])
        musica_ids = [r['musica_id'] for r in top_musicas]
        musicas_qs = Musica.objects.filter(pk__in=musica_ids, status=True).select_related('album__artista')
        musicas = sorted(musicas_qs, key=lambda m: musica_ids.index(m.pk) if m.pk in musica_ids else 99)

        top_artistas = (HistoricoReproducao.objects
                        .filter(ultima_reprod__gte=desde)
                        .values('musica__album__artista_id')
                        .annotate(total=Count('id'))
                        .order_by('-total')[:5])
        artista_ids = [r['musica__album__artista_id'] for r in top_artistas]
        artistas_qs = Artista.objects.filter(pk__in=artista_ids)
        artistas = sorted(artistas_qs, key=lambda a: artista_ids.index(a.pk) if a.pk in artista_ids else 99)

        top_album_rows = (HistoricoReproducao.objects
                          .filter(ultima_reprod__gte=desde)
                          .values('musica__album_id')
                          .annotate(total=Count('id'))
                          .order_by('-total')[:8])
        album_ids = [r['musica__album_id'] for r in top_album_rows]
        albuns_qs  = Album.objects.filter(pk__in=album_ids, status=True).select_related('artista')
        albuns     = sorted(albuns_qs, key=lambda a: album_ids.index(a.pk) if a.pk in album_ids else 99)

        data = {
            'dias':     dias,
            'musicas':  MusicaSerializer(musicas, many=True, context=ctx).data,
            'artistas': ArtistaSerializer(artistas, many=True, context=ctx).data,
            'albuns':   AlbumSerializer(albuns, many=True, context=ctx).data,
        }
        cache.set(cache_key, data, 3600)
        return Response(data)


# ─── Rádio Automática ────────────────────────────────────────────────────────

class RadioGerarView(APIView):
    """POST /api/radio/gerar/ — gera fila de reprodução baseada em semente."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        tipo   = request.data.get('tipo')   # musica | artista | album | genero | tag
        obj_id = request.data.get('id')
        if not tipo or not obj_id:
            return Response({'detail': 'Parâmetros "tipo" e "id" obrigatórios.'}, status=status.HTTP_400_BAD_REQUEST)

        musicas = self._gerar(tipo, obj_id)
        if not musicas:
            return Response({'detail': 'Nenhuma música encontrada para esta semente.'}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'fila': MusicaSerializer(musicas, many=True, context={'request': request}).data,
            'total': len(musicas),
        })

    def _gerar(self, tipo, obj_id):
        import random
        limite = 30

        if tipo == 'musica':
            try:
                semente = Musica.objects.select_related('album__artista', 'album__estilo').get(pk=obj_id, status=True)
            except Musica.DoesNotExist:
                return []
            artista = semente.album.artista
            estilo  = semente.album.estilo
            tags    = list(semente.tags.values_list('id', flat=True))

            pool = list(Musica.objects.filter(status=True)
                        .exclude(pk=semente.pk)
                        .filter(Q(album__artista=artista) | Q(album__estilo=estilo) | Q(tags__in=tags))
                        .select_related('album__artista')
                        .distinct()[:limite * 2])
            random.shuffle(pool)
            return pool[:limite]

        if tipo == 'artista':
            musicas = list(Musica.objects.filter(album__artista_id=obj_id, status=True)
                           .select_related('album__artista'))
            random.shuffle(musicas)
            return musicas[:limite]

        if tipo == 'album':
            try:
                album = Album.objects.get(pk=obj_id, status=True)
            except Album.DoesNotExist:
                return []
            pool = list(Musica.objects.filter(album__estilo=album.estilo, status=True)
                        .exclude(album=album)
                        .select_related('album__artista')[:limite * 2])
            random.shuffle(pool)
            return pool[:limite]

        if tipo == 'genero':
            pool = list(Musica.objects.filter(album__estilo_id=obj_id, status=True)
                        .select_related('album__artista')[:limite * 2])
            import random as r
            r.shuffle(pool)
            return pool[:limite]

        if tipo == 'tag':
            pool = list(Musica.objects.filter(tags__id=obj_id, status=True)
                        .select_related('album__artista')[:limite * 2])
            import random as r
            r.shuffle(pool)
            return pool[:limite]

        return []


# ─── Recomendações (rule-based) ───────────────────────────────────────────────

class RecomendacoesView(APIView):
    """GET /api/recomendacoes/<tipo>/<pk>/ — recomendações contextuais."""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, tipo, pk):
        cache_key = f'recomend_{tipo}_{pk}'
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)

        ctx = {'request': request}

        if tipo == 'album':
            try:
                album = Album.objects.select_related('artista', 'estilo').get(pk=pk, status=True)
            except Album.DoesNotExist:
                return Response({'detail': 'Álbum não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

            mais_do_artista = AlbumSerializer(
                Album.objects.filter(artista=album.artista, status=True).exclude(pk=pk).order_by('-ano_lancamento')[:5],
                many=True, context=ctx,
            ).data
            semelhantes = AlbumSerializer(
                Album.objects.filter(estilo=album.estilo, status=True).exclude(pk=pk).order_by('?')[:5],
                many=True, context=ctx,
            ).data
            data = {'mais_do_artista': mais_do_artista, 'semelhantes': semelhantes}

        elif tipo == 'artista':
            try:
                artista = Artista.objects.get(pk=pk)
            except Artista.DoesNotExist:
                return Response({'detail': 'Artista não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

            similares_ids = (Album.objects
                             .filter(artista=artista, status=True)
                             .values_list('estilo_id', flat=True))
            similares = ArtistaSerializer(
                Artista.objects.filter(albuns__estilo_id__in=similares_ids)
                .exclude(pk=pk).distinct().order_by('?')[:6],
                many=True, context=ctx,
            ).data
            data = {'similares': similares}

        elif tipo == 'musica':
            try:
                musica = Musica.objects.select_related('album__artista', 'album__estilo').get(pk=pk, status=True)
            except Musica.DoesNotExist:
                return Response({'detail': 'Música não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

            tags = list(musica.tags.values_list('id', flat=True))
            voce_pode_gostar = MusicaSerializer(
                Musica.objects.filter(
                    Q(album__estilo=musica.album.estilo) | Q(tags__in=tags), status=True
                ).exclude(pk=pk).select_related('album__artista').distinct()[:8],
                many=True, context=ctx,
            ).data
            mais_do_artista = MusicaSerializer(
                Musica.objects.filter(album__artista=musica.album.artista, status=True)
                .exclude(pk=pk).select_related('album')[:5],
                many=True, context=ctx,
            ).data
            data = {'voce_pode_gostar': voce_pode_gostar, 'mais_do_artista': mais_do_artista}

        else:
            return Response({'detail': 'Tipo inválido.'}, status=status.HTTP_400_BAD_REQUEST)

        cache.set(cache_key, data, 7200)
        return Response(data)


# ─── Estatísticas Globais ─────────────────────────────────────────────────────

class EstatisticasGlobaisView(APIView):
    """GET /api/estatisticas/globais/"""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        cached = cache.get('estatisticas_globais')
        if cached:
            return Response(cached)

        from apps.core.models import Usuario

        duracao_total = Musica.objects.filter(status=True).aggregate(t=Sum('duracao'))['t'] or 0

        data = {
            'total_musicas':      Musica.objects.filter(status=True).count(),
            'total_albuns':       Album.objects.filter(status=True).count(),
            'total_artistas':     Artista.objects.count(),
            'total_usuarios':     Usuario.objects.filter(is_active=True).count(),
            'total_playlists':    Playlist.objects.filter(publica=True).count(),
            'total_reproducoes':  HistoricoReproducao.objects.aggregate(t=Sum('total_reprod'))['t'] or 0,
            'tempo_total_acervo': round(duracao_total / 3600, 1),
        }
        cache.set('estatisticas_globais', data, 3600)
        return Response(data)
