import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi_problem.handler import add_exception_handler, new_exception_handler
from rfc9457 import BadRequestProblem, Problem, ServerProblem, UnprocessableProblem
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from src.api.area.routes import router as area_router
from src.api.auth.routes import router as auth_router
from src.api.collaborator.routes import router as collaborator_router
from src.api.config.routes import router as config_router
from src.api.export.routes import router as export_router
from src.api.permission.routes import router as permission_router
from src.api.position.routes import router as position_router
from src.api.union_status.routes import router as union_status_router
from src.api.user.routes import router as user_router
from src.api.user_role.routes import router as user_role_router
from src.api.work_place.routes import router as work_place_router
from src.core.config import settings
from src.core.limiter import limiter
from src.core.logger import logger, set_request_id

start_time = time.time()
FAVICON_PATH = Path(__file__).resolve().parent / "static" / "favicon.ico"

app = FastAPI(
  title="YMCA Permisos API",
  description="API de gestión de permisos. La sesión viaja en la cookie HttpOnly ymca_session.",
  version="0.1.0",
)


class RequestValidationProblem(UnprocessableProblem):
  type_ = "request-validation-failed"
  title = "Error de validación en la solicitud."

  _FIELD_MESSAGES = {
    "missing": "es obligatorio",
    "string_too_short": "es demasiado corto",
    "string_too_long": "es demasiado largo",
    "int_parsing": "debe ser un número entero",
    "int_type": "debe ser un número entero",
    "greater_than_equal": "está fuera del rango permitido",
    "less_than_equal": "está fuera del rango permitido",
    "bool_parsing": "debe ser verdadero o falso",
    "bool_type": "debe ser verdadero o falso",
    "json_invalid": "no es un JSON válido",
  }

  def __init__(self, errors=None, **kwargs):
    super().__init__(errors=errors, **kwargs)
    if not errors:
      self.detail = self.title
      return

    parts = []
    for error in errors:
      location = ".".join(str(item) for item in error.get("loc", []) if item != "body")
      message = self._FIELD_MESSAGES.get(error.get("type", ""), "valor inválido")
      parts.append(f"{location}: {message}" if location else message)
    self.detail = "; ".join(parts)


class InternalServerErrorProblem(ServerProblem):
  type_ = "internal-server-error"
  title = "Error interno del servidor."

  def __init__(self, detail=None, **kwargs):
    super().__init__(detail="Error interno del servidor", **kwargs)


class RateLimitProblem(BadRequestProblem):
  type_ = "rate-limit-exceeded"
  title = "Límite de solicitudes excedido."
  status = 429


def rate_limit_handler(eh, request: Request, exc: RateLimitExceeded):
  headers = None
  if hasattr(request.state, "view_rate_limit"):
    response = request.app.state.limiter._inject_headers(JSONResponse({}), request.state.view_rate_limit)
    headers = dict(response.headers)
  return RateLimitProblem(detail=f"Límite de solicitudes excedido: {exc.detail}", headers=headers)


def log_problem(request: Request, exc: Exception):
  if isinstance(exc, Problem) and exc.status < 500:
    logger.warning("%s: %s", exc.title, exc.detail, extra={"props": {"status_code": exc.status}})


eh = new_exception_handler(
  logger=logger,
  unhandled_wrappers={"422": RequestValidationProblem, "500": InternalServerErrorProblem},
  handlers={RateLimitExceeded: rate_limit_handler},
  pre_hooks=[log_problem],
)
add_exception_handler(app, eh)
app.add_exception_handler(RateLimitExceeded, eh)


@app.middleware("http")
async def log_requests(request: Request, call_next):
  request_id = str(uuid.uuid4())
  set_request_id(request_id)
  start = time.time()
  response = await call_next(request)
  duration = round((time.time() - start) * 1000, 2)
  logger.info("%s %s", request.method, request.url.path, extra={
    "props": {
      "method": request.method,
      "path": request.url.path,
      "status_code": response.status_code,
      "duration_ms": duration,
    }
  })
  return response


@app.middleware("http")
async def security_headers(request: Request, call_next):
  response = await call_next(request)
  response.headers.setdefault("X-Content-Type-Options", "nosniff")
  response.headers.setdefault("X-Frame-Options", "DENY")
  response.headers.setdefault("Referrer-Policy", "no-referrer")
  response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
  response.headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'")
  if settings.COOKIE_SECURE:
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
  return response


app.add_middleware(
  CORSMiddleware,
  allow_origins=settings.cors_origins_list,
  allow_credentials=True,
  allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
  allow_headers=["*"],
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.get("/health")
@limiter.exempt
async def health():
  return {
    "status": "Api Running",
    "swagger": "/docs",
    "uptime_seconds": round(time.time() - start_time, 2),
  }


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
  return FileResponse(FAVICON_PATH)


app.include_router(auth_router, prefix="/api")
app.include_router(config_router, prefix="/api")
app.include_router(export_router, prefix="/api")
app.include_router(area_router, prefix="/api")
app.include_router(work_place_router, prefix="/api")
app.include_router(collaborator_router, prefix="/api")
app.include_router(permission_router, prefix="/api")
app.include_router(position_router, prefix="/api")
app.include_router(union_status_router, prefix="/api")
app.include_router(user_router, prefix="/api")
app.include_router(user_role_router, prefix="/api")
