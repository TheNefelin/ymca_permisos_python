from fastapi import APIRouter
from starlette.status import HTTP_200_OK

from src.core.config import settings
from src.schemas import dtos

router = APIRouter(prefix="/config", tags=["config"])


@router.get(
  "",
  response_model=dtos.PublicConfigResponse,
  status_code=HTTP_200_OK,
  summary="Configuración pública en tiempo de ejecución",
  description="Solo valores que ya son públicos en el navegador (p. ej. el Client ID de Google)."
)
async def get_config():
  return dtos.PublicConfigResponse(google_client_id=settings.GOOGLE_CLIENT_ID)
