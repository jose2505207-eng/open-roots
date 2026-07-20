"""Projects, farms, and fields — org-scoped resources the workflow domain hangs off.

Boundaries are stored as GeoJSON dicts in a JSON column (decision D1): no
PostGIS in this slice.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from openroots_api.models.base import Base, JSONType, UUIDPrimaryKeyMixin, utcnow


class Project(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "projects"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Farm(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "farms"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    project_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Field(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "fields"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    project_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=True, index=True
    )
    farm_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("farms.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    boundary: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
