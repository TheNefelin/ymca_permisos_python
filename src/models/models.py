from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
  Boolean, Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, Numeric,
  SmallInteger, String, Text, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base

# ======================================================================
# Maestros
# ======================================================================


class Area(Base):
  __tablename__ = "ymca_areas"

  id_area: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  work_places: Mapped[list["WorkPlace"]] = relationship(back_populates="area")


class WorkPlace(Base):
  __tablename__ = "ymca_work_places"

  id_work_place: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  area_id: Mapped[int] = mapped_column(Integer, ForeignKey("ymca_areas.id_area"), nullable=False)
  name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
  code: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)
  address: Mapped[str] = mapped_column(String(255), nullable=False)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  area: Mapped["Area"] = relationship(back_populates="work_places")
  collaborators: Mapped[list["Collaborator"]] = relationship(
    secondary="ymca_collaborator_work_places", back_populates="work_places"
  )


class UnionStatus(Base):
  __tablename__ = "ymca_union_status"

  id_union_status: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
  days: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  collaborators: Mapped[list["Collaborator"]] = relationship(back_populates="union_status")


class Position(Base):
  __tablename__ = "ymca_positions"

  id_position: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ======================================================================
# Auth y usuarios
# ======================================================================


class UserRole(Base):
  __tablename__ = "ymca_user_roles"

  id_user_role: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  users: Mapped[list["User"]] = relationship(back_populates="user_role")


class User(Base):
  __tablename__ = "ymca_users"

  id_user: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  collaborator_id: Mapped[int | None] = mapped_column(
    Integer, ForeignKey("ymca_collaborators.id_collaborator"), unique=True, nullable=True
  )
  email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
  google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
  picture_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
  user_role_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_user_roles.id_user_role"), nullable=False
  )
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  user_role: Mapped["UserRole"] = relationship(back_populates="users")
  collaborator: Mapped["Collaborator | None"] = relationship(back_populates="user")
  sessions: Mapped[list["Session"]] = relationship(back_populates="user")

  @property
  def has_google_identity(self) -> bool:
    return self.google_sub is not None


class Session(Base):
  __tablename__ = "ymca_sessions"

  id_session: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  user_id: Mapped[int] = mapped_column(Integer, ForeignKey("ymca_users.id_user"), nullable=False)
  token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

  user: Mapped["User"] = relationship(back_populates="sessions")


# ======================================================================
# Colaboradores
# ======================================================================


class Collaborator(Base):
  __tablename__ = "ymca_collaborators"

  id_collaborator: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  rut: Mapped[str] = mapped_column(String(12), nullable=False, unique=True)
  first_name: Mapped[str] = mapped_column(String(100), nullable=False)
  last_name: Mapped[str] = mapped_column(String(100), nullable=False)
  maternal_last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
  union_status_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_union_status.id_union_status"), nullable=False, default=1
  )
  position_id: Mapped[int | None] = mapped_column(
    Integer, ForeignKey("ymca_positions.id_position"), nullable=True
  )
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  union_status: Mapped["UnionStatus"] = relationship(back_populates="collaborators")
  position: Mapped["Position | None"] = relationship()
  work_places: Mapped[list["WorkPlace"]] = relationship(
    secondary="ymca_collaborator_work_places", back_populates="collaborators"
  )
  user: Mapped["User | None"] = relationship(back_populates="collaborator", uselist=False)


class CollaboratorWorkPlace(Base):
  __tablename__ = "ymca_collaborator_work_places"

  collaborator_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_collaborators.id_collaborator"), primary_key=True
  )
  work_place_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_work_places.id_work_place"), primary_key=True
  )
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ======================================================================
# Permisos
# ======================================================================


class PermissionPeriod(Base):
  __tablename__ = "ymca_permission_periods"

  id_permission_period: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
  value: Mapped[Decimal] = mapped_column(Numeric(3, 1), nullable=False)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PermissionStatus(Base):
  __tablename__ = "ymca_permission_statuses"

  id_permission_status: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  name: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
  counts_toward_limit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
  is_operational: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Permission(Base):
  __tablename__ = "ymca_permissions"

  id_permission: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  collaborator_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_collaborators.id_collaborator"), nullable=False
  )
  permission_status_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_permission_statuses.id_permission_status"), nullable=False, default=1
  )
  reason: Mapped[str | None] = mapped_column(Text, nullable=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

  collaborator: Mapped["Collaborator"] = relationship()
  permission_status: Mapped["PermissionStatus"] = relationship()
  details: Mapped[list["PermissionDetail"]] = relationship(
    back_populates="permission", order_by="PermissionDetail.permission_date"
  )


class PermissionDetail(Base):
  __tablename__ = "ymca_permission_details"
  __table_args__ = (
    ForeignKeyConstraint(
      ["permission_id", "collaborator_id"],
      ["ymca_permissions.id_permission", "ymca_permissions.collaborator_id"],
    ),
  )

  id_permission_detail: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  permission_id: Mapped[int] = mapped_column(Integer, nullable=False)
  collaborator_id: Mapped[int] = mapped_column(Integer, nullable=False)
  permission_date: Mapped[date] = mapped_column(Date, nullable=False)
  permission_period_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("ymca_permission_periods.id_permission_period"), nullable=False
  )
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

  permission: Mapped["Permission"] = relationship(back_populates="details")
  permission_period: Mapped["PermissionPeriod"] = relationship()


# ======================================================================
# Auditoría
# ======================================================================


class AuditLog(Base):
  __tablename__ = "ymca_audit_log"

  id_audit: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
  user_id: Mapped[int | None] = mapped_column(
    Integer, ForeignKey("ymca_users.id_user", ondelete="SET NULL"), nullable=True
  )
  actor_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
  action: Mapped[str] = mapped_column(String(20), nullable=False)
  entity: Mapped[str] = mapped_column(String(50), nullable=False)
  entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
  old_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
  new_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
  request_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
