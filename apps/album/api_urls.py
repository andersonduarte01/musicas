from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register('tags',           api_views.TagViewSet,                basename='tag')
router.register('estilos',        api_views.EstiloViewSet,             basename='estilo')
router.register('artistas',       api_views.ArtistaViewSet,            basename='artista')
router.register('albuns',         api_views.AlbumViewSet,              basename='album')
router.register('musicas',        api_views.MusicaViewSet,             basename='musica')
router.register('historico',      api_views.HistoricoReproducaoViewSet, basename='historico')
router.register('curtidas',       api_views.CurtidaMusicaViewSet,      basename='curtida')
router.register('downloads',      api_views.DownloadViewSet,           basename='download')
router.register('fila',           api_views.FilaReproducaoViewSet,     basename='fila')
router.register('playlists',      api_views.PlaylistViewSet,           basename='playlist')
router.register('playlist-itens', api_views.ItemPlaylistViewSet,       basename='playlist-item')
router.register('colecoes',       api_views.ColecaoViewSet,            basename='colecao')
router.register('colecao-itens',  api_views.ItemColecaoViewSet,        basename='colecao-item')
router.register('favoritos',      api_views.ListaFavoritosViewSet,     basename='favoritos')
router.register('favoritos-itens',api_views.ItemListaFavoritosViewSet, basename='favoritos-item')

urlpatterns = [
    path('', include(router.urls)),
    path('downloads/<int:musica_id>/arquivo/', api_views.DownloadArquivoView.as_view(), name='api-download-arquivo'),
    path('historico/<int:musica_id>/',      api_views.HistoricoUpdateView.as_view(),    name='api-historico-update'),
    path('curtidas/<int:musica_id>/',       api_views.CurtidaToggleView.as_view(),      name='api-curtida-toggle'),
    path('player/estado/',                  api_views.EstadoPlayerView.as_view(),       name='api-player-estado'),
    path('busca/',                          api_views.BuscaAPIView.as_view(),           name='api-busca'),
    path('trending/',                       api_views.TrendingAPIView.as_view(),        name='api-trending'),
    path('estatisticas/globais/',           api_views.EstatisticasGlobaisView.as_view(),  name='api-estatisticas-globais'),
    path('radio/gerar/',                    api_views.RadioGerarView.as_view(),           name='api-radio-gerar'),
    path('recomendacoes/<str:tipo>/<int:pk>/', api_views.RecomendacoesView.as_view(),     name='api-recomendacoes'),
]
