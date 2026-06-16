from django.urls import path
from . import views

app_name = 'album'

urlpatterns = [
    # ─── Navegação principal ───────────────────────────────────────────────────
    path('explorar/',                    views.ExplorarView.as_view(),      name='explorar'),
    path('albuns/',                      views.ListaAlbuns.as_view(),       name='lista_albuns'),
    path('album/<slug:slug>/',           views.AlbumDetailView.as_view(),   name='album_detail'),
    path('artista/<slug:slug>/',         views.ArtistaDetailView.as_view(), name='artista_detail'),
    path('busca/',                       views.BuscaView.as_view(),         name='busca'),
    path('biblioteca/',                  views.BibliotecaView.as_view(),    name='biblioteca'),
    path('favoritos/',                   views.FavoritosView.as_view(),     name='favoritos'),
    path('perfil/',                      views.PerfilView.as_view(),        name='perfil'),
    path('perfil/<int:pk>/',             views.PerfilView.as_view(),        name='perfil_usuario'),

    # ─── Tags ─────────────────────────────────────────────────────────────────
    path('tags/',                           views.TagListView.as_view(),       name='tags'),
    path('tag/<slug:slug>/',                views.TagDetailView.as_view(),     name='tag_detail'),

    # ─── Trending ─────────────────────────────────────────────────────────────
    path('explorar/em-alta/',               views.TrendingView.as_view(),      name='em_alta'),

    # ─── Playlists / Coleções / Listas ────────────────────────────────────────
    path('playlist/<int:pk>/',              views.PlaylistDetailView.as_view(),        name='playlist_detail'),
    path('colecao/<int:pk>/',              views.ColecaoDetailView.as_view(),          name='colecao_detail'),
    path('lista-favoritos/<int:pk>/',      views.ListaFavoritosDetailView.as_view(),   name='lista_favoritos_detail'),

    # ─── Modo TV ──────────────────────────────────────────────────────────────
    path('tv/',                             views.TVView.as_view(),            name='tv'),
    path('tv/album/<slug:slug>/',           views.TVAlbumView.as_view(),       name='tv_album'),

    # ─── QR Code ─────────────────────────────────────────────────────────────
    path('qr/<str:tipo>/<str:ref>/',             views.QRCodeView.as_view(),            name='qr_code'),

    # ─── Formulários / gestão de conteúdo ────────────────────────────────────
    path('album/<int:album>/musicas/',        views.MusicaView.as_view(),          name='arquivos_musicais'),
    path('album/genero/',                     views.AddEstilo.as_view(),           name='add_estilo'),
    path('album/lista/generos/',              views.ListaEstilos.as_view(),        name='lista_estilos'),
    path('album/adicionar/',                  views.AddAlbum.as_view(),            name='add_album'),
    path('album/<slug:slug>/editar/',         views.EditarAlbumView.as_view(),     name='album_editar'),
    path('album/songs/<int:album>/',          views.MusicasLista.as_view(),        name='musicas'),
    path('album/genero/<str:nacionalidade>/', views.Nacionalidade.as_view(),       name='nacionalidade'),
    path('album/<str:estilo>/genero/',        views.Genero.as_view(),              name='genero'),
    path('artista/novo/',                     views.AddArtistaView.as_view(),      name='add_artista'),
    path('artista/<slug:slug>/editar/',       views.EditarArtistaView.as_view(),   name='artista_editar'),
]
