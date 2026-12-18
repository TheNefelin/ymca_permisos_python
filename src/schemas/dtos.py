from datetime import date, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T")

# ======================================================================
# Base
# ======================================================================


class AppModel(BaseModel):
  model_config = ConfigDict(from_attributes=True)


# ======================================================================
# Paginación
# ======================================================================


class PaginationRequest(BaseModel):
  page: int = Field(default=1, ge=1)
  limit: int = Field(default=20, ge=1, le=100)
  search: str | None = None


class PaginationResponse(BaseModel, Generic[T]):
  page: int
  limit: int
  total: int
  items: list[T]


# ======================================================================
# Auth
# ======================================================================


class PublicConfigResponse(BaseModel):
  google_client_id: str


class DevLoginRequest(BaseModel):
  email: str = Field(min_length=3, max_length=255)

  @field_validator("email")
  @classmethod
  def normalize_email(cls, value: str) -> str:
    return value.strip().lower()


class GoogleLoginRequest(BaseModel):
  access_token: str = Field(min_length=10, max_length=4096)


class UserRoleResponse(AppModel):
  id_user_role: int
  name: str
  is_enabled: bool
  created_at: datetime
  updated_at: datetime


class MeResponse(AppModel):
  id_user: int
  email: str
  picture_url: str | None = None
  user_role: UserRoleResponse


# ======================================================================
# Usuarios
# ======================================================================


class EnabledRequest(BaseModel):
  is_enabled: bool


class UserCollaboratorResponse(AppModel):
  id_collaborator: int
  rut: str
  first_name: str
  last_name: str


class UserResponse(AppModel):
  id_user: int
  email: str
  is_enabled: bool
  user_role: UserRoleResponse
  collaborator: UserCollaboratorResponse | None
  has_google_identity: bool
  created_at: datetime
  updated_at: datetime


class UserUpdateRequest(BaseModel):
  email: str | None = Field(default=None, min_length=3, max_length=255)
  user_role_id: int | None = Field(default=None, ge=1)

  @field_validator("email")
  @classmethod
  def normalize_email(cls, value: str | None) -> str | None:
    return value.strip().lower() if value else value


class UserCreateRequest(BaseModel):
  email: str = Field(min_length=3, max_length=255)
  user_role_id: int = Field(ge=1)
  collaborator_id: int | None = Field(default=None, ge=1)

  @field_validator("email")
  @classmethod
  def normalize_email(cls, value: str) -> str:
    return value.strip().lower()


# ======================================================================
# Roles
# ======================================================================


class UserRoleRequest(BaseModel):
  name: str = Field(min_length=1, max_length=50)

  @field_validator("name")
  @classmethod
  def normalize_name(cls, value: str) -> str:
    # Sin lowercase: el nombre es identificador y etiqueta a la vez ("Administrador").
    return value.strip()


# ======================================================================
# Áreas y lugares de trabajo
# ======================================================================


class AreaResponse(AppModel):
  id_area: int
  name: str
  is_enabled: bool
  created_at: datetime
  updated_at: datetime


class WorkPlaceResponse(AppModel):
  id_work_place: int
  name: str
  code: str | None
  address: str
  is_enabled: bool
  area: AreaResponse
  created_at: datetime
  updated_at: datetime


class WorkPlaceRequest(BaseModel):
  area_id: int = Field(ge=1)
  name: str = Field(min_length=1, max_length=100)
  code: str | None = Field(default=None, max_length=50)
  address: str = Field(min_length=1, max_length=255)

  @field_validator("name", "address")
  @classmethod
  def strip_text(cls, value: str) -> str:
    return value.strip()

  @field_validator("code")
  @classmethod
  def normalize_code(cls, value: str | None) -> str | None:
    if value is None:
      return None
    return value.strip() or None


class AreaRequest(BaseModel):
  name: str = Field(min_length=1, max_length=100)

  @field_validator("name")
  @classmethod
  def strip_name(cls, value: str) -> str:
    return value.strip()


# ======================================================================
# Colaboradores
# ======================================================================


class UnionStatusResponse(AppModel):
  id_union_status: int
  name: str
  days: int
  is_enabled: bool
  created_at: datetime
  updated_at: datetime


class UnionStatusRequest(BaseModel):
  name: str = Field(min_length=1, max_length=30)
  days: int = Field(ge=0, le=366)

  @field_validator("name")
  @classmethod
  def strip_name(cls, value: str) -> str:
    return value.strip()


class CollaboratorImportRequest(BaseModel):
  content: str = Field(min_length=1)


class CollaboratorImportError(BaseModel):
  row: int
  rut: str | None = None
  detail: str


class CollaboratorImportResponse(BaseModel):
  created: int
  updated: int
  failed: list[CollaboratorImportError]


class CollaboratorImportTemplateResponse(BaseModel):
  content: str


class PositionRequest(BaseModel):
  name: str = Field(min_length=1, max_length=100)

  @field_validator("name")
  @classmethod
  def strip_name(cls, value: str) -> str:
    return value.strip()


class PositionResponse(AppModel):
  id_position: int
  name: str
  is_enabled: bool


class CollaboratorResponse(AppModel):
  id_collaborator: int
  rut: str
  first_name: str
  last_name: str
  maternal_last_name: str | None
  union_status: UnionStatusResponse
  position: PositionResponse | None
  work_places: list[WorkPlaceResponse]
  created_at: datetime
  updated_at: datetime


class CollaboratorRequest(BaseModel):
  rut: str = Field(min_length=3, max_length=12)
  first_name: str = Field(min_length=1, max_length=100)
  last_name: str = Field(min_length=1, max_length=100)
  maternal_last_name: str | None = Field(default=None, max_length=100)
  union_status_id: int = Field(ge=1)
  position_id: int | None = Field(default=None, ge=1)
  work_place_ids: list[int] = Field(default_factory=list)

  @field_validator("rut")
  @classmethod
  def normalize_rut(cls, value: str) -> str:
    return value.strip().replace(".", "").upper()

  @field_validator("first_name", "last_name", "maternal_last_name")
  @classmethod
  def strip_names(cls, value: str | None) -> str | None:
    return value.strip() if value else value


# ======================================================================
# Permisos
# ======================================================================


class PermissionPeriodResponse(AppModel):
  id_permission_period: int
  name: str
  value: float


class PermissionStatusResponse(AppModel):
  id_permission_status: int
  name: str
  counts_toward_limit: bool
  is_operational: bool


class PermissionDetailResponse(AppModel):
  id_permission_detail: int
  permission_date: date
  permission_period: PermissionPeriodResponse


class PermissionResponse(AppModel):
  id_permission: int
  permission_status: PermissionStatusResponse
  details: list[PermissionDetailResponse]
  total_days: float
  created_at: datetime
  updated_at: datetime


class PermissionCollaboratorResponse(AppModel):
  id_collaborator: int
  rut: str
  first_name: str
  last_name: str
  maternal_last_name: str | None
  union_status: UnionStatusResponse
  work_places: list[WorkPlaceResponse]


class PermissionByIdResponse(AppModel):
  id_permission: int
  reason: str | None
  permission_status: PermissionStatusResponse
  details: list[PermissionDetailResponse]
  total_days: float
  collaborator: PermissionCollaboratorResponse
  created_at: datetime
  updated_at: datetime


class PermissionSummaryResponse(BaseModel):
  year: int
  limit_days: int
  used_days: float
  pending_days: float
  remaining_days: float
  total_permissions: int


class PermissionCatalogsResponse(BaseModel):
  periods: list[PermissionPeriodResponse]
  statuses: list[PermissionStatusResponse]


class PermissionDetailRequest(BaseModel):
  permission_date: date
  permission_period_id: int = Field(ge=1)


class PermissionRequest(BaseModel):
  collaborator_id: int = Field(ge=1)
  reason: str | None = Field(default=None, max_length=500)
  details: list[PermissionDetailRequest] = Field(min_length=1)

  @field_validator("reason")
  @classmethod
  def normalize_reason(cls, value: str | None) -> str | None:
    if value is None:
      return None
    return value.strip() or None

  @field_validator("details")
  @classmethod
  def unique_details(cls, value: list[PermissionDetailRequest]) -> list[PermissionDetailRequest]:
    keys = [(d.permission_date, d.permission_period_id) for d in value]
    if len(keys) != len(set(keys)):
      raise ValueError("no se puede repetir la misma fecha y jornada")
    return value
