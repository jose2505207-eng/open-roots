# ADR-0008: Compile-time trusted module registration

Status: accepted · Date: 2026-07-19

## Context
Dynamic loading of uploaded module code is a remote-code-execution surface and a
support burden. The first modules are first-party; community modules arrive later.

## Decision
Modules are Python/TypeScript packages present in the codebase (or installed as
trusted packages) and listed in platform configuration. The registry imports each
listed module, validates its `ModuleManifest` (compatibility range, dependencies,
config schema), and drives its lifecycle hooks. No runtime execution of uploaded or
untrusted code, ever, in this phase.

**Future path (documented, not implemented):** signed module packages — maintainer
signature + platform allowlist, manifest-declared capabilities as a permission
boundary, and installation via an admin-reviewed flow. Frontend module federation may
accompany it; the `ModuleFrontend` registration interface is already shaped for that.

## Consequences
Enabling a new module requires a deploy — acceptable for the initial team scale, and
organization-level *activation* of already-deployed modules is still dynamic through
the API.
