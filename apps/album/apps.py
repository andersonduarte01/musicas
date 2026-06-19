from django.apps import AppConfig


class AlbumConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.album'

    def ready(self):
        import apps.album.signals  # noqa
