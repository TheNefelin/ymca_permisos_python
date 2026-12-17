"""Dependencias transversales de la API.

Fachada: la implementación vive en `core.security` (única fuente de verdad).
Aquí solo se reexporta para que los routers importen desde
`src.core.dependencies` sin cambiar sus imports.
"""

from src.core.security import get_current_user, get_work_place_scope, require_admin, verify_csrf

__all__ = ["get_current_user", "get_work_place_scope", "require_admin", "verify_csrf"]
