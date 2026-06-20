from rest_framework import serializers

from .models import (
    Album, Artista, Colecao, CurtidaMusica, Download, EstadoPlayer,
    Estilo, FilaReproducao, HistoricoReproducao, ItemColecao,
    ItemListaFavoritos, ItemPlaylist, ListaFavoritos, Musica,
    Playlist, Tag,
)


class TagSerializer(serializers.ModelSerializer):
    cor_exibicao = serializers.ReadOnlyField()

    class Meta:
        model  = Tag
        fields = ('id', 'nome', 'slug', 'cor', 'cor_exibicao')
        read_only_fields = ('slug',)


class EstiloSerializer(serializers.ModelSerializer):
    caminho_completo = serializers.ReadOnlyField()
    is_raiz          = serializers.ReadOnlyField()
    cor_fallback     = serializers.ReadOnlyField()

    class Meta:
        model  = Estilo
        fields = (
            'id', 'estilo', 'slug', 'pai', 'nacionalidade',
            'descricao', 'cor_destaque',
            'caminho_completo', 'is_raiz', 'cor_fallback',
        )
        read_only_fields = ('slug',)


class ArtistaSerializer(serializers.ModelSerializer):
    total_albuns    = serializers.ReadOnlyField()
    cor_fallback    = serializers.ReadOnlyField()
    imagem_exibicao = serializers.ReadOnlyField()

    class Meta:
        model  = Artista
        fields = (
            'id', 'nome', 'slug', 'foto', 'bio', 'nacionalidade',
            'total_albuns', 'cor_fallback', 'imagem_exibicao',
            'criado', 'atualizado',
        )
        read_only_fields = ('slug', 'criado', 'atualizado')


class AlbumSerializer(serializers.ModelSerializer):
    artista_nome    = serializers.CharField(source='artista.nome', read_only=True)
    estilo_nome     = serializers.CharField(source='estilo.estilo', read_only=True)
    total_faixas    = serializers.ReadOnlyField()
    cor_fallback    = serializers.ReadOnlyField()
    imagem_exibicao = serializers.ReadOnlyField()

    class Meta:
        model  = Album
        fields = (
            'id', 'nome_album', 'slug', 'capa', 'descricao',
            'artista', 'artista_nome',
            'estilo', 'estilo_nome',
            'tags', 'ano_lancamento', 'status',
            'total_faixas', 'cor_fallback', 'imagem_exibicao',
            'criado', 'atualizado',
        )
        read_only_fields = ('slug', 'criado', 'atualizado')


class MusicaSerializer(serializers.ModelSerializer):
    artista_nome      = serializers.CharField(source='artista.nome', read_only=True)
    album_nome        = serializers.CharField(source='album.nome_album', read_only=True)
    duracao_formatada = serializers.ReadOnlyField()
    capa              = serializers.SerializerMethodField()
    cor_fallback      = serializers.SerializerMethodField()

    class Meta:
        model  = Musica
        fields = (
            'id', 'musica', 'slug', 'arquivo_musical',
            'album', 'album_nome', 'artista_nome',
            'numero_faixa', 'duracao', 'duracao_formatada',
            'capa', 'cor_fallback',
            'letra', 'total_reprod', 'tags', 'status',
            'criado', 'atualizado',
        )
        read_only_fields = ('slug', 'total_reprod', 'criado', 'atualizado')

    def get_capa(self, obj):
        return obj.album.imagem_exibicao

    def get_cor_fallback(self, obj):
        return obj.album.cor_fallback


class HistoricoReproducaoSerializer(serializers.ModelSerializer):
    musica_nome  = serializers.CharField(source='musica.musica', read_only=True)
    artista_nome = serializers.CharField(source='musica.album.artista.nome', read_only=True)
    album_nome   = serializers.CharField(source='musica.album.nome_album', read_only=True)
    capa         = serializers.SerializerMethodField()

    class Meta:
        model  = HistoricoReproducao
        fields = (
            'id', 'musica', 'musica_nome', 'artista_nome', 'album_nome', 'capa',
            'posicao_segundos', 'ultima_reprod', 'total_reprod', 'concluida',
        )
        read_only_fields = ('ultima_reprod', 'total_reprod')

    def get_capa(self, obj):
        return obj.musica.album.imagem_exibicao


class CurtidaMusicaSerializer(serializers.ModelSerializer):
    musica_nome  = serializers.CharField(source='musica.musica', read_only=True)
    artista_nome = serializers.CharField(source='musica.album.artista.nome', read_only=True)
    capa         = serializers.SerializerMethodField()

    class Meta:
        model  = CurtidaMusica
        fields = ('id', 'musica', 'musica_nome', 'artista_nome', 'capa', 'criado')
        read_only_fields = ('criado',)

    def get_capa(self, obj):
        return obj.musica.album.imagem_exibicao


class EstadoPlayerSerializer(serializers.ModelSerializer):
    class Meta:
        model  = EstadoPlayer
        fields = (
            'id', 'musica_atual', 'posicao_segundos',
            'volume', 'modo_repeticao', 'modo_aleatorio', 'atualizado',
        )
        read_only_fields = ('atualizado',)


class DownloadSerializer(serializers.ModelSerializer):
    musica_nome  = serializers.CharField(source='musica.musica', read_only=True)
    artista_nome = serializers.CharField(source='musica.album.artista.nome', read_only=True)
    album_nome   = serializers.CharField(source='musica.album.nome_album', read_only=True)
    capa         = serializers.SerializerMethodField()

    class Meta:
        model  = Download
        fields = (
            'id', 'musica', 'musica_nome', 'artista_nome', 'album_nome', 'capa',
            'data_download', 'sincronizado',
        )
        read_only_fields = ('data_download',)

    def get_capa(self, obj):
        return obj.musica.album.imagem_exibicao


class FilaReproducaoSerializer(serializers.ModelSerializer):
    musica_nome       = serializers.CharField(source='musica.musica', read_only=True)
    artista_nome      = serializers.CharField(source='musica.album.artista.nome', read_only=True)
    duracao_formatada = serializers.CharField(source='musica.duracao_formatada', read_only=True)
    capa              = serializers.SerializerMethodField()

    class Meta:
        model  = FilaReproducao
        fields = (
            'id', 'musica', 'musica_nome', 'artista_nome',
            'duracao_formatada', 'capa', 'ordem', 'adicionado_em',
        )
        read_only_fields = ('adicionado_em',)

    def get_capa(self, obj):
        return obj.musica.album.imagem_exibicao


# ─── Sessão 3 ────────────────────────────────────────────────────────────────

class PlaylistSerializer(serializers.ModelSerializer):
    total_faixas = serializers.ReadOnlyField()

    class Meta:
        model  = Playlist
        fields = (
            'id', 'nome', 'descricao', 'usuario', 'imagem',
            'publica', 'total_faixas', 'criado', 'atualizado',
        )
        read_only_fields = ('criado', 'atualizado')


class ItemPlaylistSerializer(serializers.ModelSerializer):
    musica_nome       = serializers.CharField(source='musica.musica', read_only=True)
    artista_nome      = serializers.CharField(source='musica.album.artista.nome', read_only=True)
    duracao_formatada = serializers.CharField(source='musica.duracao_formatada', read_only=True)
    capa              = serializers.SerializerMethodField()

    class Meta:
        model  = ItemPlaylist
        fields = (
            'id', 'playlist', 'musica', 'musica_nome',
            'artista_nome', 'duracao_formatada', 'capa',
            'ordem', 'adicionado_em',
        )
        read_only_fields = ('adicionado_em',)

    def get_capa(self, obj):
        return obj.musica.album.imagem_exibicao


class ColecaoSerializer(serializers.ModelSerializer):
    total_itens = serializers.ReadOnlyField()

    class Meta:
        model  = Colecao
        fields = (
            'id', 'nome', 'descricao', 'usuario', 'imagem',
            'publica', 'total_itens', 'criado', 'atualizado',
        )
        read_only_fields = ('criado', 'atualizado')


class ItemColecaoSerializer(serializers.ModelSerializer):
    tipo         = serializers.SerializerMethodField()
    musica_nome  = serializers.SerializerMethodField()
    album_nome   = serializers.SerializerMethodField()
    artista_nome = serializers.SerializerMethodField()

    class Meta:
        model  = ItemColecao
        fields = (
            'id', 'colecao', 'musica', 'album',
            'tipo', 'musica_nome', 'album_nome', 'artista_nome',
            'adicionado_em',
        )
        read_only_fields = ('adicionado_em',)

    def get_tipo(self, obj):
        return 'musica' if obj.musica_id else 'album'

    def get_musica_nome(self, obj):
        return obj.musica.musica if obj.musica else None

    def get_album_nome(self, obj):
        if obj.album:
            return obj.album.nome_album
        if obj.musica:
            return obj.musica.album.nome_album
        return None

    def get_artista_nome(self, obj):
        if obj.musica:
            return obj.musica.album.artista.nome
        if obj.album:
            return obj.album.artista.nome
        return None


class ListaFavoritosSerializer(serializers.ModelSerializer):
    total_itens = serializers.ReadOnlyField()

    class Meta:
        model  = ListaFavoritos
        fields = (
            'id', 'nome', 'usuario', 'tipo', 'publica',
            'total_itens', 'criado', 'atualizado',
        )
        read_only_fields = ('criado', 'atualizado')


class ItemListaFavoritosSerializer(serializers.ModelSerializer):
    tipo         = serializers.SerializerMethodField()
    musica_nome  = serializers.SerializerMethodField()
    album_nome   = serializers.SerializerMethodField()
    artista_nome = serializers.SerializerMethodField()

    class Meta:
        model  = ItemListaFavoritos
        fields = (
            'id', 'lista', 'musica', 'album',
            'tipo', 'musica_nome', 'album_nome', 'artista_nome',
            'ordem', 'adicionado_em',
        )
        read_only_fields = ('adicionado_em',)

    def get_tipo(self, obj):
        return 'musica' if obj.musica_id else 'album'

    def get_musica_nome(self, obj):
        return obj.musica.musica if obj.musica else None

    def get_album_nome(self, obj):
        if obj.album:
            return obj.album.nome_album
        if obj.musica:
            return obj.musica.album.nome_album
        return None

    def get_artista_nome(self, obj):
        if obj.musica:
            return obj.musica.album.artista.nome
        if obj.album:
            return obj.album.artista.nome
        return None
