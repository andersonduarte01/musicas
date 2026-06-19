from datetime import timedelta

from django.core.cache import cache
from django.db.models import Count
from django.utils import timezone
from django.views.generic import TemplateView

from ..album.models import (
    Album, Artista, CurtidaMusica, Download,
    Estilo, HistoricoReproducao, Musica, Playlist, Tag,
)


class Index(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # ── Continuar Ouvindo ─────────────────────────────────────────────────
        if user.is_authenticated:
            context['continuar_ouvindo'] = (
                user.historico
                .filter(concluida=False)
                .select_related('musica__album__artista')
                .order_by('-ultima_reprod')[:6]
            )
        else:
            context['continuar_ouvindo'] = []

        # ── Em Alta Esta Semana (trending 7d) — cache apenas os IDs ──────────
        ids_alta = cache.get('home_em_alta_ids')
        if ids_alta is None:
            desde = timezone.now() - timedelta(days=7)
            top = (HistoricoReproducao.objects
                   .filter(ultima_reprod__gte=desde)
                   .values('musica_id')
                   .annotate(total=Count('id'))
                   .order_by('-total')[:10])
            ids_alta = [r['musica_id'] for r in top]
            cache.set('home_em_alta_ids', ids_alta, 3600)
        if ids_alta:
            qs = (Musica.objects
                  .filter(pk__in=ids_alta, status=True)
                  .select_related('album__artista'))
            em_alta = sorted(qs, key=lambda m: ids_alta.index(m.pk) if m.pk in ids_alta else 99)
        else:
            em_alta = []
        context['em_alta'] = em_alta

        # ── Adicionados Recentemente ──────────────────────────────────────────
        context['albuns_recentes'] = (
            Album.objects
            .filter(status=True)
            .select_related('artista')
            .order_by('-criado')[:8]
        )

        # ── Mais Reproduzidos (global) ────────────────────────────────────────
        context['mais_ouvidas'] = (
            Musica.objects
            .filter(status=True, total_reprod__gt=0)
            .select_related('album__artista')
            .order_by('-total_reprod')[:10]
        )

        # ── Recomendados para Você (autenticado) — cache apenas os IDs ───────
        if user.is_authenticated:
            cache_key = f'home_recomendados_ids_{user.pk}'
            ids_rec = cache.get(cache_key)
            if ids_rec is None:
                top_artistas = list(
                    HistoricoReproducao.objects
                    .filter(usuario=user)
                    .values('musica__album__artista_id')
                    .annotate(total=Count('id'))
                    .order_by('-total')[:3]
                    .values_list('musica__album__artista_id', flat=True)
                )
                albuns_ouvidos = list(
                    HistoricoReproducao.objects
                    .filter(usuario=user)
                    .values_list('musica__album_id', flat=True)
                    .distinct()
                )
                ids_rec = list(
                    Album.objects
                    .filter(artista_id__in=top_artistas, status=True)
                    .exclude(pk__in=albuns_ouvidos)
                    .order_by('?')
                    .values_list('pk', flat=True)[:8]
                )
                cache.set(cache_key, ids_rec, 7200)
            context['recomendados'] = (
                list(Album.objects.filter(pk__in=ids_rec).select_related('artista'))
                if ids_rec else []
            )
        else:
            context['recomendados'] = []

        # ── Suas Curtidas Recentes (autenticado) ──────────────────────────────
        if user.is_authenticated:
            context['curtidas_recentes'] = (
                user.curtidas
                .select_related('musica__album__artista')
                .order_by('-criado')[:8]
            )
        else:
            context['curtidas_recentes'] = []

        # ── Descobrir Artistas (aleatório) — cache apenas os IDs ──────────────
        ids_art = cache.get('home_descobrir_artistas_ids')
        if ids_art is None:
            ids_art = list(Artista.objects.order_by('?').values_list('pk', flat=True)[:8])
            cache.set('home_descobrir_artistas_ids', ids_art, 3600)
        context['descobrir_artistas'] = (
            list(Artista.objects.filter(pk__in=ids_art)) if ids_art else []
        )

        # ── Álbuns Aleatórios — cache apenas os IDs ───────────────────────────
        ids_ale = cache.get('home_albuns_aleatorios_ids')
        if ids_ale is None:
            ids_ale = list(
                Album.objects
                .filter(status=True)
                .order_by('?')
                .values_list('pk', flat=True)[:8]
            )
            cache.set('home_albuns_aleatorios_ids', ids_ale, 3600)
        context['albuns_aleatorios'] = (
            list(Album.objects.filter(pk__in=ids_ale).select_related('artista'))
            if ids_ale else []
        )

        # ── Últimos Downloads (autenticado) ───────────────────────────────────
        if user.is_authenticated:
            context['downloads_recentes'] = (
                Download.objects
                .filter(usuario=user)
                .select_related('musica__album__artista')
                .order_by('-data_download')[:8]
            )
        else:
            context['downloads_recentes'] = []

        # ── Gêneros em destaque ───────────────────────────────────────────────
        context['estilos_destaque'] = (
            Estilo.objects
            .filter(pai__isnull=True)
            .annotate(total=Count('album'))
            .order_by('-total')[:8]
        )

        # ── Tags populares ────────────────────────────────────────────────────
        context['tags_populares'] = (
            Tag.objects
            .annotate(total=Count('musicas'))
            .order_by('-total')[:15]
        )

        # ── Playlists do usuário ──────────────────────────────────────────────
        if user.is_authenticated:
            context['playlists_usuario'] = (
                Playlist.objects
                .filter(usuario=user)
                .order_by('-atualizado')[:4]
            )
        else:
            context['playlists_usuario'] = []

        # ── Estatísticas globais ──────────────────────────────────────────────
        context['stats'] = {
            'total_musicas':  Musica.objects.filter(status=True).count(),
            'total_albuns':   Album.objects.filter(status=True).count(),
            'total_artistas': Artista.objects.count(),
        }

        return context
