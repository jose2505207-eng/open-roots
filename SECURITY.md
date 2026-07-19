# Security Policy

## Reporting a vulnerability

Please do **not** open public issues for security vulnerabilities. Report them
privately to the maintainers (a dedicated security contact address will be published
before public launch; until then, use the repository owner's contact).

Include: affected component, reproduction steps, impact assessment, and any
suggested fix. You will receive an acknowledgment within 7 days.

## Scope

The platform handles farm operational data, personal information of field crews, and
organization-confidential geospatial data. Highest-sensitivity areas:

- Tenant isolation (organization/project scoping)
- Authentication and session handling
- Object-storage access (signed URLs, upload validation)
- Module permission boundaries

## Supported versions

Pre-1.0: only the `main` branch receives security fixes.

## Handling

Confirmed vulnerabilities get a fix on `main`, a CHANGELOG entry, and — once the
project has releases — a coordinated advisory. Credit is given unless the reporter
prefers otherwise.
