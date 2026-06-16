from django.contrib import admin

from .models import (
    Album, Artista, Colecao, CurtidaMusica, Download, EstadoPlayer,
    Estilo, FilaReproducao, HistoricoReproducao, ItemColecao,
    ItemListaFavoritos, ItemPlaylist, ListaFavoritos, Musica,
    Playlist, Tag,
)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display        = ('nome', 'slug', 'cor')
    prepopulated_fields = {'slug': ('nome',)}


@admin.register(Estilo)
class EstiloAdmin(admin.ModelAdmin):
    list_display        = ('estilo', 'nacionalidade', 'pai', 'cor_destaque')
    list_filter         = ('nacionalidade', 'pai')
    prepopulated_fields = {'slug': ('estilo',)}


@admin.register(Artista)
class ArtistaAdmin(admin.ModelAdmin):
    list_display        = ('nome', 'nacionalidade', 'total_albuns', 'criado')
    search_fields       = ('nome',)
    list_filter         = ('nacionalidade',)
    prepopulated_fields = {'slug': ('nome',)}


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display        = ('nome_album', 'artista', 'estilo', 'ano_lancamento', 'status', 'usuario')
    list_filter         = ('status', 'estilo', 'artista')
    search_fields       = ('nome_album', 'artista__nome')
    prepopulated_fields = {'slug': ('nome_album',)}
    filter_horizontal   = ('tags',)


@admin.register(Musica)
class MusicaAdmin(admin.ModelAdmin):
    list_display      = ('musica', 'album', 'numero_faixa', 'duracao_formatada', 'total_reprod', 'status')
    list_filter       = ('status', 'album__artista')
    search_fields     = ('musica', 'album__nome_album')
    filter_horizontal = ('tags',)


@admin.register(HistoricoReproducao)
class HistoricoReproducaoAdmin(admin.ModelAdmin):
    list_display    = ('usuario', 'musica', 'total_reprod', 'concluida', 'ultima_reprod')
    list_filter     = ('concluida',)
    search_fields   = ('usuario__email', 'musica__musica')
    readonly_fields = ('ultima_reprod',)


@admin.register(CurtidaMusica)
class CurtidaMusicaAdmin(admin.ModelAdmin):
    list_display    = ('usuario', 'musica', 'criado')
    search_fields   = ('usuario__email', 'musica__musica')
    readonly_fields = ('criado',)


@admin.register(EstadoPlayer)
class EstadoPlayerAdmin(admin.ModelAdmin):
    list_display    = ('usuario', 'musica_atual', 'volume', 'modo_repeticao', 'modo_aleatorio')
    readonly_fields = ('atualizado',)


@admin.register(Download)
class DownloadAdmin(admin.ModelAdmin):
    list_display    = ('usuario', 'musica', 'data_download', 'sincronizado')
    list_filter     = ('sincronizado',)
    search_fields   = ('usuario__email', 'musica__musica')
    readonly_fields = ('data_download',)


@admin.register(FilaReproducao)
class FilaReproducaoAdmin(admin.ModelAdmin):
    list_display    = ('usuario', 'musica', 'ordem', 'adicionado_em')
    list_filter     = ('usuario',)
    readonly_fields = ('adicionado_em',)


# ─── Sessão 3 ────────────────────────────────────────────────────────────────

class ItemPlaylistInline(admin.TabularInline):
    model  = ItemPlaylist
    extra  = 0
    fields = ('musica', 'ordem')


@admin.register(Playlist)
class PlaylistAdmin(admin.ModelAdmin):
    list_display    = ('nome', 'usuario', 'total_faixas', 'publica', 'atualizado')
    list_filter     = ('publica',)
    search_fields   = ('nome', 'usuario__email')
    readonly_fields = ('criado', 'atualizado')
    inlines         = [ItemPlaylistInline]


class ItemColecaoInline(admin.TabularInline):
    model  = ItemColecao
    extra  = 0
    fields = ('musica', 'album')


@admin.register(Colecao)
class ColecaoAdmin(admin.ModelAdmin):
    list_display    = ('nome', 'usuario', 'total_itens', 'publica', 'atualizado')
    list_filter     = ('publica',)
    search_fields   = ('nome', 'usuario__email')
    readonly_fields = ('criado', 'atualizado')
    inlines         = [ItemColecaoInline]


class ItemListaFavoritosInline(admin.TabularInline):
    model  = ItemListaFavoritos
    extra  = 0
    fields = ('musica', 'album', 'ordem')


@admin.register(ListaFavoritos)
class ListaFavoritosAdmin(admin.ModelAdmin):
    list_display    = ('nome', 'usuario', 'tipo', 'total_itens', 'publica', 'atualizado')
    list_filter     = ('tipo', 'publica')
    search_fields   = ('nome', 'usuario__email')
    readonly_fields = ('criado', 'atualizado')
    inlines         = [ItemListaFavoritosInline]
