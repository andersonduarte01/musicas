from django.urls import path
from . import views
from apps.usuarios.views import EditarPerfilView as UsuarioEditarPerfilView

app_name = 'album'

urlpatterns = [

    # ── Explorar ──────────────────────────────────────────────────────────────
    path('explorar/',                         views.ExplorarView.as_view(),              name='explorar'),
    path('explorar/em-alta/',                 views.TrendingView.as_view(),              name='em_alta'),
    path('explorar/generos/',                 views.ListaEstilos.as_view(),              name='explorar_generos'),
    path('explorar/genero/<slug:slug>/',      views.ExplorarGeneroDetailView.as_view(),  name='explorar_genero'),
    path('explorar/artistas/',                views.ExplorarArtistasView.as_view(),      name='explorar_artistas'),
    path('explorar/novidades/',               views.ExplorarNovidadesView.as_view(),     name='explorar_novidades'),

    # ── Álbuns ────────────────────────────────────────────────────────────────
    path('albuns/',                           views.ListaAlbuns.as_view(),               name='lista_albuns'),
    path('album/adicionar/',                  views.AddAlbum.as_view(),                  name='add_album'),
    path('album/genero/',                     views.AddEstilo.as_view(),                 name='add_estilo'),
    path('album/<int:album>/musicas/',        views.MusicaView.as_view(),                name='arquivos_musicais'),
    path('album/songs/<int:album>/',          views.MusicasLista.as_view(),              name='musicas'),
    path('album/<slug:slug>/editar/',         views.EditarAlbumView.as_view(),           name='album_editar'),
    path('album/<slug:slug>/',                views.AlbumDetailView.as_view(),           name='album_detail'),

    # ── Artistas ──────────────────────────────────────────────────────────────
    path('artista/novo/',                     views.AddArtistaView.as_view(),            name='add_artista'),
    path('artista/<slug:slug>/editar/',       views.EditarArtistaView.as_view(),         name='artista_editar'),
    path('artista/<slug:slug>/',              views.ArtistaDetailView.as_view(),         name='artista_detail'),

    # ── Gêneros (legado) ──────────────────────────────────────────────────────
    path('album/genero/<str:nacionalidade>/', views.Nacionalidade.as_view(),             name='nacionalidade'),
    path('album/lista/generos/',              views.ListaEstilos.as_view(),              name='lista_estilos'),
    path('album/<str:estilo>/genero/',        views.Genero.as_view(),                    name='genero'),

    # ── Tags ──────────────────────────────────────────────────────────────────
    path('tags/',                             views.TagListView.as_view(),               name='tags'),
    path('tag/<slug:slug>/',                  views.TagDetailView.as_view(),             name='tag_detail'),

    # ── Busca ─────────────────────────────────────────────────────────────────
    path('busca/',                            views.BuscaView.as_view(),                 name='busca'),

    # ── Biblioteca ────────────────────────────────────────────────────────────
    path('biblioteca/',          views.BibliotecaView.as_view(),                                               name='biblioteca'),
    path('biblioteca/historico/', views.BibliotecaView.as_view(extra_context={'secao_ativa': 'historico'}),   name='biblioteca_historico'),
    path('biblioteca/downloads/', views.BibliotecaView.as_view(extra_context={'secao_ativa': 'downloads'}),   name='biblioteca_downloads'),
    path('biblioteca/playlists/', views.BibliotecaView.as_view(extra_context={'secao_ativa': 'playlists'}),   name='biblioteca_playlists'),
    path('biblioteca/colecoes/',  views.BibliotecaView.as_view(extra_context={'secao_ativa': 'colecoes'}),    name='biblioteca_colecoes'),

    # ── Favoritos ─────────────────────────────────────────────────────────────
    path('favoritos/',            views.FavoritosView.as_view(),                                               name='favoritos'),
    path('favoritos/curtidas/',   views.FavoritosView.as_view(extra_context={'secao_ativa': 'curtidas'}),     name='favoritos_curtidas'),
    path('favoritos/listas/',     views.FavoritosView.as_view(extra_context={'secao_ativa': 'listas'}),       name='favoritos_listas'),

    # ── Playlists / Coleções / Listas ─────────────────────────────────────────
    path('playlist/<int:pk>/',              views.PlaylistDetailView.as_view(),        name='playlist_detail'),
    path('colecao/<int:pk>/',               views.ColecaoDetailView.as_view(),         name='colecao_detail'),
    path('lista-favoritos/<int:pk>/',       views.ListaFavoritosDetailView.as_view(),  name='lista_favoritos_detail'),

    # ── Perfil ────────────────────────────────────────────────────────────────
    path('perfil/',                          views.PerfilView.as_view(),               name='perfil'),
    path('perfil/<int:pk>/',                 views.PerfilView.as_view(),               name='perfil_usuario'),
    path('perfil/editar/',                   UsuarioEditarPerfilView.as_view(),        name='perfil_editar'),

    # ── Modo TV ───────────────────────────────────────────────────────────────
    path('tv/',                              views.TVView.as_view(),                   name='tv'),
    path('tv/album/<slug:slug>/',            views.TVAlbumView.as_view(),              name='tv_album'),

    # ── Rádio ─────────────────────────────────────────────────────────────────
    path('radio/<str:tipo>/<str:ref>/',      views.RadioView.as_view(),                name='radio'),

    # ── QR Code ───────────────────────────────────────────────────────────────
    path('qr/<str:tipo>/<str:ref>/',         views.QRCodeView.as_view(),               name='qr_code'),
]
