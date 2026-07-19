## What

<!-- One or two sentences: what does this change do? -->

## Why

<!-- Link the issue, or explain the motivation. -->

## Checklist

- [ ] `make test lint typecheck` pass locally
- [ ] Tests added/updated for behavior changes (never weakened to pass)
- [ ] Module boundaries respected (no cross-module imports or schema access)
- [ ] New dependencies justified below (and in an ADR if architectural)
- [ ] Security-sensitive changes (auth, tenancy, uploads, permissions) include isolation tests
- [ ] Docs/ADRs updated where behavior or architecture changed

## Notes for reviewers

<!-- Anything that needs extra attention? -->
