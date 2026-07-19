# Governance

Open Roots is in the **bootstrap phase**: a single maintainer (the project owner)
holds final decision authority over architecture, releases, and licensing.

## Decision making

- Day-to-day decisions: maintainers, in issues and PRs.
- Architectural decisions: recorded as ADRs in `docs/adr/`; an accepted ADR is
  binding until superseded by a later ADR.
- Module API / event-contract changes: require a versioned migration path —
  breaking an existing module contract without a version bump is never acceptable.

## Roadmap toward open governance

As the community grows, the project intends to move to:

1. **Maintainer team** — commit rights earned through sustained quality
   contributions; two-approval rule for core changes.
2. **Module ownership** — community modules owned and released by their authors,
   with the platform team owning only the contract (`module-sdk`).
3. **Steering group** — once there are ≥3 independent maintainers, a lightweight
   steering group decides roadmap priorities and contested ADRs by lazy consensus,
   falling back to majority vote.

## Trademarks and branding

"Open Roots", "Keyline Studio", and "AgaveField" naming decisions rest with the
project owner until a governance body exists.
