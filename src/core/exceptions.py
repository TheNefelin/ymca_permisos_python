from rfc9457 import (
  BadRequestProblem,
  ConflictProblem,
  ForbiddenProblem,
  NotFoundProblem,
  Problem,
  UnauthorisedProblem,
)


class AppError(Problem):
  def __init__(self, message: str, status_code: int = 400):
    self.message = message
    super().__init__(title=message, detail=message, status=status_code, type_="app-error")


class NotFoundError(NotFoundProblem):
  type_ = "not-found"
  title = "Recurso no encontrado."

  def __init__(self, entity: str = "Recurso"):
    super().__init__(detail=f"{entity} no encontrado")
    self.message = self.detail


class ConflictError(ConflictProblem):
  type_ = "conflict"
  title = "Conflicto de recurso."

  def __init__(self, message: str = "El recurso ya existe"):
    super().__init__(detail=message)
    self.message = message


class BadRequestError(BadRequestProblem):
  type_ = "bad-request"
  title = "Solicitud inválida."

  def __init__(self, message: str = "Solicitud inválida"):
    super().__init__(detail=message)
    self.message = message


class UnauthorizedError(UnauthorisedProblem):
  type_ = "unauthorized"
  title = "No autorizado."

  def __init__(self, message: str = "Token inválido o expirado"):
    super().__init__(detail=message)
    self.message = message


class ForbiddenError(ForbiddenProblem):
  type_ = "forbidden"
  title = "Acceso denegado."

  def __init__(self, message: str = "Permisos insuficientes"):
    super().__init__(detail=message)
    self.message = message


class UpstreamError(Problem):
  type_ = "upstream-unavailable"
  title = "Servicio externo no disponible."

  def __init__(self, message: str = "Servicio externo no disponible"):
    super().__init__(detail=message, status=502)
    self.message = message
