"""Module implementation protocol and registry interfaces.

The registries are intentionally minimal protocols in Phase 1; the concrete core
implementations arrive with the module registry in Phase 3. Modules should treat
these as the *only* integration points with the platform.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from openroots_module_sdk.manifest import ModuleManifest


class RouterRegistry(Protocol):
    def include_router(self, router: Any, *, prefix: str = "") -> None: ...


class PermissionRegistry(Protocol):
    def register(self, key: str, description: str) -> None: ...


class EventRegistry(Protocol):
    def publishes(self, event_type: str, schema_version: int) -> None: ...
    def subscribe(self, event_type: str, schema_version: int, handler: Any) -> None: ...


class JobRegistry(Protocol):
    def register(self, job_type: str, handler: Any) -> None: ...


class MigrationRegistry(Protocol):
    def register(self, migrations_path: str) -> None: ...


class HealthRegistry(Protocol):
    def register(self, name: str, check: Any) -> None: ...


@runtime_checkable
class OpenRootsModule(Protocol):
    """The contract a module package implements and exports.

    Lifecycle (driven by the core registry, Phase 3):
    register → install → migrate → enable → health_check* → disable → uninstall.
    Disable never deletes data; uninstall requires explicit destroy_data=True.
    """

    manifest: ModuleManifest

    def register_routes(self, registry: RouterRegistry) -> None: ...
    def register_permissions(self, registry: PermissionRegistry) -> None: ...
    def register_events(self, registry: EventRegistry) -> None: ...
    def register_jobs(self, registry: JobRegistry) -> None: ...
    def register_migrations(self, registry: MigrationRegistry) -> None: ...
    def register_health_checks(self, registry: HealthRegistry) -> None: ...
