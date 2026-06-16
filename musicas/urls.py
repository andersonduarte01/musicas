from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.http import HttpResponse
import os

def _serve_sw(request):
    sw_path = os.path.join(settings.BASE_DIR, 'apps', 'core', 'static', 'sw.js')
    with open(sw_path, 'r', encoding='utf-8') as f:
        return HttpResponse(f.read(), content_type='application/javascript')

def _serve_manifest(request):
    path = os.path.join(settings.BASE_DIR, 'apps', 'core', 'static', 'manifest.json')
    with open(path, 'r', encoding='utf-8') as f:
        return HttpResponse(f.read(), content_type='application/manifest+json')

urlpatterns = [
    path('offline/',       TemplateView.as_view(template_name='album/offline.html'), name='offline'),
    path('sw.js',          _serve_sw,       name='sw'),
    path('manifest.json',  _serve_manifest, name='manifest'),
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('apps.core.urls', namespace='core')),
    path('', include('apps.album.urls', namespace='album')),
    path('users/', include('apps.usuarios.urls', namespace='users')),
    path('api/', include('apps.album.api_urls')),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
