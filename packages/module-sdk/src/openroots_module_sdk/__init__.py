"""Open Roots module SDK — the only surface modules may build against.

Modules depend on this package, `openroots-event-contracts`, and public core APIs.
They never import platform internals or other modules' implementations.
"""

from openroots_module_sdk.manifest import (
    EventBinding,
    HealthCheckInfo,
    JobTypeDefinition,
    ModuleDependency,
    ModuleManifest,
    ModuleStatus,
    NavigationContribution,
    PermissionDefinition,
)
from openroots_module_sdk.protocol import OpenRootsModule

__version__ = "0.1.0"

__all__ = [
    "EventBinding",
    "HealthCheckInfo",
    "JobTypeDefinition",
    "ModuleDependency",
    "ModuleManifest",
    "ModuleStatus",
    "NavigationContribution",
    "OpenRootsModule",
    "PermissionDefinition",
]
