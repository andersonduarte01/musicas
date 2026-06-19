from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import EstadoPlayer, HistoricoReproducao, Musica


@receiver(post_save, sender='core.Usuario')
def criar_estado_player(sender, instance, created, **kwargs):
    if created:
        EstadoPlayer.objects.create(usuario=instance)


@receiver(post_save, sender=HistoricoReproducao)
def atualizar_musica_total_reprod(sender, instance, **kwargs):
    total = (
        HistoricoReproducao.objects
        .filter(musica=instance.musica)
        .aggregate(total=Sum('total_reprod'))['total'] or 0
    )
    Musica.objects.filter(pk=instance.musica.pk).update(total_reprod=total)


@receiver(post_save, sender=HistoricoReproducao)
def atualizar_usuario_tempo_total(sender, instance, **kwargs):
    from apps.core.models import Usuario
    historicos = (
        HistoricoReproducao.objects
        .filter(usuario=instance.usuario, concluida=True)
        .select_related('musica')
    )
    tempo = sum(
        int(h.musica.duracao.total_seconds()) * h.total_reprod
        for h in historicos
        if h.musica.duracao
    )
    Usuario.objects.filter(pk=instance.usuario.pk).update(tempo_total_seg=tempo)
