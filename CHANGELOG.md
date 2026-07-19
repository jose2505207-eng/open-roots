# Changelog

All notable changes to Open Roots are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning will follow
[SemVer](https://semver.org) once releases begin.

## [Unreleased]

### Added
- Phase 1 foundation: monorepo layout, ADRs 0001–0008, architecture documentation.
- FastAPI core service scaffold with typed settings, startup validation, structured
  JSON logging, request IDs, `/health` and `/ready` endpoints, structured errors.
- Worker service scaffold with heartbeat logging.
- `packages/module-sdk`: typed `ModuleManifest` contract and `OpenRootsModule`
  protocol, with validation tests.
- React + Vite web shell scaffold.
- Docker Compose environment: PostgreSQL/PostGIS, Redis, MinIO (+ bucket init),
  API, worker.
- Makefile developer commands, `.env.example`, GitHub Actions CI.
- Open-source project documents (README, CONTRIBUTING, SECURITY, GOVERNANCE,
  ROADMAP, CODE_OF_CONDUCT, LICENSE placeholder).
