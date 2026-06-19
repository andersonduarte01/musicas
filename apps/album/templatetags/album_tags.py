import hashlib

from django import template
from django.templatetags.static import static
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def pluralize_pt(value, arg='s'):
    """Pluraliza em português: {{ count|pluralize_pt:"ns" }} → "álbuns"."""
    parts = arg.split(',') if ',' in arg else ['', arg]
    singular, plural = parts[0], parts[-1]
    try:
        return singular if int(value) == 1 else plural
    except (ValueError, TypeError):
        return plural


# ─── Tamanhos padronizados ───────────────────────────────────────────────────
_SIZES = {
    'xs':  ('w-8  h-8',  'text-sm'),
    'sm':  ('w-10 h-10', 'text-sm'),
    'md':  ('w-16 h-16', 'text-lg'),
    'lg':  ('w-40 h-40', 'text-4xl'),
    'xl':  ('w-56 h-56', 'text-6xl'),
    'full': ('w-full h-full', 'text-4xl'),
}


def _gradient(seed: str):
    """Retorna (cor1, cor2) como hex derivado do seed."""
    h = hashlib.md5(seed.encode()).hexdigest()
    c1 = f'#{h[:6]}'
    # cor secundária: escurecer ligeiramente multiplicando por 0.65
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    c2 = '#{:02x}{:02x}{:02x}'.format(int(r * 0.65), int(g * 0.65), int(b * 0.65))
    return c1, c2


def _cover_html(image_url, initials, seed, size_key, shape, extra_class):
    w_class, txt_class = _SIZES.get(size_key, _SIZES['md'])
    border_radius = 'rounded-full' if shape == 'circle' else 'rounded-xl'
    combined = f'{w_class} {border_radius} overflow-hidden flex-shrink-0 {extra_class}'.strip()

    if image_url:
        return mark_safe(
            f'<div class="{combined}">'
            f'<img src="{image_url}" class="w-full h-full object-cover" loading="lazy" alt="">'
            f'</div>'
        )

    c1, c2 = _gradient(seed)
    initial = (initials or '?')[0].upper()
    return mark_safe(
        f'<div class="{combined} flex items-center justify-center {txt_class} font-bold text-white select-none"'
        f' style="background:linear-gradient(135deg,{c1},{c2})">'
        f'{initial}'
        f'</div>'
    )


@register.filter
def thumb(field):
    """Retorna URL do thumbnail de qualquer StdImageField, ou '' em caso de erro."""
    try:
        return field.thumbnail.url if field else ''
    except Exception:
        return ''


@register.filter
def album_thumb(field):
    """Retorna URL do thumbnail de capa de álbum, ou imagem padrão de música."""
    try:
        if field:
            return field.thumbnail.url
    except Exception:
        pass
    return static('default/music.jfif')


@register.filter
def artista_thumb(field):
    """Retorna URL do thumbnail de foto de artista, ou imagem padrão de artista."""
    try:
        if field:
            return field.thumbnail.url
    except Exception:
        pass
    return static('default/artista.jpg')


@register.filter
def genero_thumb(field):
    """Retorna URL do thumbnail de imagem de gênero, ou imagem padrão de gênero."""
    try:
        if field:
            return field.thumbnail.url
    except Exception:
        pass
    return static('default/genero.jfif')


@register.simple_tag
def album_cover(album, size='md', extra_class=''):
    """{% album_cover album size="lg" %}"""
    try:
        url = album.capa.thumbnail.url if album.capa else None
    except Exception:
        url = None
    if not url:
        url = static('default/music.jfif')
    seed = getattr(album, 'nome_album', '') or str(album)
    return _cover_html(url, seed, seed, size, 'square', extra_class)


@register.simple_tag
def artista_cover(artista, size='md', extra_class=''):
    """{% artista_cover artista size="lg" %}"""
    try:
        url = artista.foto.thumbnail.url if artista.foto else None
    except Exception:
        url = None
    if not url:
        url = static('default/artista.jpg')
    seed = getattr(artista, 'nome', '') or str(artista)
    return _cover_html(url, seed, seed, size, 'circle', extra_class)


@register.simple_tag
def tag_badge(tag, extra_class=''):
    """{% tag_badge tag %} — pill colorida com cor da tag."""
    try:
        cor = tag.cor_exibicao
    except AttributeError:
        cor = '#' + hashlib.md5(str(tag).encode()).hexdigest()[:6]
    nome = getattr(tag, 'nome', str(tag))
    return mark_safe(
        f'<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium text-white {extra_class}"'
        f' style="background-color:{cor}cc">'
        f'{nome}'
        f'</span>'
    )
