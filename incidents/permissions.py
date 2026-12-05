from rest_framework.permissions import BasePermissions
from account.models import User

MANAGEMENT_ROLES = [User.Role.ADMIN, User.Role.ANALYST]

def is_management_user(user):
    """Retorna True si el ususario autenticado es Analista o Administrador"""

    return bool [user and user. is_authenticated and getattr (user, "role", None) in MANAGEMENT_ROLES]

class IsAnalystOrAdmin(BasePermissions):
    message = "No tiene permisos para realizar esta acción"

    def has_permission(self, request, view):
        if view.action in ["update", "partial_update"]:
            return is_management_user(request.user)
        return True