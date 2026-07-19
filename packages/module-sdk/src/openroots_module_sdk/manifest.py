"""Typed module manifest — the contract every Open Roots module declares.

Validated at registration and enablement (Phase 3 registry). Breaking changes to
this schema require a core API version bump.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MODULE_ID_PATTERN = r"^[a-z][a-z0-9-]{2,63}$"
SEMVER_PATTERN = r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$"
PERMISSION_KEY_PATTERN = r"^[a-z][a-z0-9-]*:[a-z][a-z0-9_.]*$"
EVENT_TYPE_PATTERN = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$"


class ModuleStatus(StrEnum):
    EXPERIMENTAL = "experimental"
    BETA = "beta"
    STABLE = "stable"
    DEPRECATED = "deprecated"


class ModuleDependency(BaseModel):
    """Dependency on another module, with an optional version range."""

    model_config = ConfigDict(frozen=True)

    module_id: str = Field(pattern=MODULE_ID_PATTERN)
    version_range: str = "*"


class NavigationContribution(BaseModel):
    """A navigation entry the shell renders when the module is enabled."""

    model_config = ConfigDict(frozen=True)

    id: str
    label: str
    path: str
    icon: str | None = None
    order: int = 100

    @field_validator("path")
    @classmethod
    def _safe_path(cls, value: str) -> str:
        if not value.startswith("/") or ".." in value:
            raise ValueError(f"navigation path must be absolute and traversal-free: {value!r}")
        return value


class PermissionDefinition(BaseModel):
    """A permission the module contributes, namespaced by its module ID."""

    model_config = ConfigDict(frozen=True)

    key: str = Field(
        pattern=PERMISSION_KEY_PATTERN, description="e.g. 'agave-field:work_order.create'"
    )
    description: str


class EventBinding(BaseModel):
    """An event type the module publishes or subscribes to, always versioned."""

    model_config = ConfigDict(frozen=True)

    event_type: str = Field(
        pattern=EVENT_TYPE_PATTERN, description="e.g. 'dataset.processing_completed'"
    )
    schema_version: int = Field(ge=1)


class JobTypeDefinition(BaseModel):
    """A background-job type the module executes through the shared job system."""

    model_config = ConfigDict(frozen=True)

    job_type: str = Field(pattern=r"^[a-z][a-z0-9_]{2,63}$")
    description: str
    stages: tuple[str, ...] = ()


class HealthCheckInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    timeout_seconds: float = Field(default=5.0, gt=0, le=60)


class ModuleManifest(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str = Field(pattern=MODULE_ID_PATTERN)
    name: str
    version: str = Field(pattern=SEMVER_PATTERN)
    description: str
    maintainer: str
    license: str

    core_api_version: str = Field(
        min_length=1, description="Required core API version range, e.g. '>=1,<2'"
    )
    dependencies: tuple[ModuleDependency, ...] = ()
    optional_dependencies: tuple[ModuleDependency, ...] = ()

    backend_capabilities: tuple[str, ...] = ()
    frontend_entry: str | None = None
    navigation: tuple[NavigationContribution, ...] = ()
    permissions: tuple[PermissionDefinition, ...] = ()
    config_schema: dict[str, Any] | None = None

    events_published: tuple[EventBinding, ...] = ()
    events_subscribed: tuple[EventBinding, ...] = ()
    job_types: tuple[JobTypeDefinition, ...] = ()

    migrations_path: str | None = None
    health_check: HealthCheckInfo | None = None
    api_prefix: str | None = Field(
        default=None, description="Mounted under /api/v1/modules/{module_id}; defaults to '/'"
    )
    status: ModuleStatus = ModuleStatus.EXPERIMENTAL

    @field_validator("api_prefix")
    @classmethod
    def _safe_api_prefix(cls, value: str | None) -> str | None:
        if value is not None and (not value.startswith("/") or ".." in value):
            raise ValueError(f"api_prefix must be absolute and traversal-free: {value!r}")
        return value

    @model_validator(mode="after")
    def _cross_field_rules(self) -> ModuleManifest:
        for permission in self.permissions:
            namespace = permission.key.split(":", 1)[0]
            if namespace != self.module_id:
                raise ValueError(
                    f"permission {permission.key!r} must be namespaced by module {self.module_id!r}"
                )
        all_deps = [d.module_id for d in self.dependencies + self.optional_dependencies]
        if self.module_id in all_deps:
            raise ValueError(f"module {self.module_id!r} cannot depend on itself")
        if len(set(all_deps)) != len(all_deps):
            raise ValueError("duplicate module dependency declarations")
        return self
