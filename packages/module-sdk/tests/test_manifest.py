import pytest
from openroots_module_sdk import (
    EventBinding,
    ModuleDependency,
    ModuleManifest,
    ModuleStatus,
    NavigationContribution,
    PermissionDefinition,
)
from pydantic import ValidationError


def sample_manifest(**overrides: object) -> ModuleManifest:
    base: dict[str, object] = {
        "module_id": "agave-field",
        "name": "AgaveField",
        "version": "0.1.0",
        "description": "Farm and field operations",
        "maintainer": "Open Roots maintainers",
        "license": "LicenseRef-Pending",
        "core_api_version": ">=1,<2",
        "permissions": [
            PermissionDefinition(
                key="agave-field:work_order.create", description="Create work orders"
            )
        ],
        "events_published": [EventBinding(event_type="work_order.created", schema_version=1)],
        "navigation": [
            NavigationContribution(id="agave-field", label="AgaveField", path="/agave-field")
        ],
        "status": ModuleStatus.EXPERIMENTAL,
    }
    base.update(overrides)
    return ModuleManifest.model_validate(base)


def test_valid_manifest_builds() -> None:
    manifest = sample_manifest()
    assert manifest.module_id == "agave-field"
    assert manifest.events_published[0].schema_version == 1


def test_module_id_format_enforced() -> None:
    with pytest.raises(ValidationError):
        sample_manifest(module_id="Not Valid!")


def test_version_must_be_semver() -> None:
    with pytest.raises(ValidationError):
        sample_manifest(version="v1")


def test_permissions_must_be_namespaced_by_module() -> None:
    with pytest.raises(ValidationError, match="must be namespaced"):
        sample_manifest(
            permissions=[PermissionDefinition(key="other-module:thing.do", description="x")]
        )


def test_events_must_be_versioned() -> None:
    with pytest.raises(ValidationError):
        EventBinding(event_type="work_order.created", schema_version=0)


def test_self_dependency_rejected() -> None:
    with pytest.raises(ValidationError, match="cannot depend on itself"):
        sample_manifest(dependencies=[ModuleDependency(module_id="agave-field")])


def test_traversal_unsafe_paths_rejected() -> None:
    with pytest.raises(ValidationError):
        sample_manifest(api_prefix="/../../admin")
    with pytest.raises(ValidationError):
        NavigationContribution(id="x", label="X", path="relative/path")


def test_manifest_is_immutable() -> None:
    manifest = sample_manifest()
    with pytest.raises(ValidationError):
        manifest.name = "changed"  # type: ignore[misc]
