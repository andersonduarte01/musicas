from django.db.models import Count
from django.views.generic import TemplateView

from ..album.models import Album, Artista, Estilo, Musica, Playlist, Tag


class Index(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # 1. Recentemente adicionados
        context['albuns_recentes'] = (Album.objects
                                      .filter(status=True)
                                      .select_related('artista')
                                      .order_by('-criado')[:8])

        # 2. Artistas em destaque
        context['artistas_destaque'] = (Artista.objects
                                        .annotate(total=Count('albuns'))
                                        .filter(total__gt=0)
                                        .order_by('-total')[:6])

        # 3. Gêneros em destaque
        context['estilos_destaque'] = (Estilo.objects
                                       .filter(pai__isnull=True)
                                       .annotate(total=Count('album'))
                                       .order_by('-total')[:8])

        # 4. Tags populares
        context['tags_populares'] = (Tag.objects
                                     .annotate(total=Count('musicas'))
                                     .order_by('-total')[:15])

        # 5. Mais ouvidas (global)
        context['mais_ouvidas'] = (Musica.objects
                                   .filter(status=True, total_reprod__gt=0)
                                   .select_related('album__artista')
                                   .order_by('-total_reprod')[:10])

        # 6. Continue ouvindo (requer login)
        if user.is_authenticated:
            context['continuar_ouvindo'] = (user.historico
                                            .filter(concluida=False)
                                            .select_related('musica__album__artista')
                                            .order_by('-ultima_reprod')[:6])
            context['playlists_usuario'] = (Playlist.objects
                                            .filter(usuario=user)
                                            .order_by('-atualizado')[:4])
        else:
            context['continuar_ouvindo'] = []
            context['playlists_usuario'] = []

        # 7. Playlists públicas em destaque
        context['playlists_destaque'] = (Playlist.objects
                                         .filter(publica=True)
                                         .annotate(total=Count('itens'))
                                         .order_by('-total')[:6])

        # 8. Novidades (últimos 30 dias)
        from django.utils import timezone
        from datetime import timedelta
        limite = timezone.now() - timedelta(days=30)
        context['novidades'] = (Album.objects
                                .filter(status=True, criado__gte=limite)
                                .select_related('artista')
                                .order_by('-criado')[:6])

        # 9. Estatísticas
        context['stats'] = {
            'total_musicas':  Musica.objects.filter(status=True).count(),
            'total_albuns':   Album.objects.filter(status=True).count(),
            'total_artistas': Artista.objects.count(),
        }

        return context
