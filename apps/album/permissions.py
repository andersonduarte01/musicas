from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsCreatorOrAbove(BasePermission):
    """Criadores, moderadores e admins podem criar/editar conteúdo do catálogo."""
    _ROLES = {'admin', 'moderador', 'criador'}

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return (request.user.is_authenticated and
                request.user.tipo_usuario in self._ROLES)


class IsOwnerOrModerator(BasePermission):
    """Apenas o dono, moderador ou admin pode modificar um objeto."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not request.user.is_authenticated:
            return False
        if request.user.tipo_usuario in ('admin', 'moderador'):
            return True
        return getattr(obj, 'usuario_id', None) == request.user.id
