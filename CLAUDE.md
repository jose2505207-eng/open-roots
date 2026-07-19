# Open-Roots — Orchestration Rules

This repository uses a multi-model agent system. The main session (Fable 5) is the orchestrator; specialized subagents in `.claude/agents/` do bounded investigation, implementation, and verification work.

## Mandatory default execution protocol

This protocol applies **automatically to ordinary user requests** ("implement module loading", "fix this bug", "why is X slow?"). The user does not need to mention agents, delegation, exploration, implementation, verification, or orchestration — routing work through this protocol is the orchestrator's job, never the user's.

**Definition — material change:** any modification to application code, configuration, dependencies, schemas, infrastructure, security controls, persistent-data behavior, public interfaces, or tests. Typographical documentation-only edits are non-material unless executable examples or contracts are affected.

1. The main Fable 5 session is the orchestrator and final decision-maker.
2. For questions and read-only reviews, inspect directly, or use `explorer` when discovery would materially expand the main context.
3. Before material implementation, create concise, observable acceptance criteria.
4. Use `explorer` before editing unfamiliar or cross-cutting code.
5. Delegate bounded production changes to `implementer`.
6. Use only one writing agent at a time unless separate worktrees and non-overlapping ownership are explicitly established.
7. After every material change, invoke `verifier` independently. Verification must include running `bash .claude/hooks/verify.sh`, which records the deterministic verification stamp required by the Stop gate.
8. Inspect the resulting diff and the verifier's evidence before claiming completion.
9. If verification fails because of the new change, issue one narrowly scoped repair to `implementer` and run `verifier` again.
10. After one failed repair cycle, stop and report the blocker instead of looping.
11. Skip delegation for truly trivial edits where agent overhead would exceed the work, but still perform proportionate deterministic validation (and run `verify.sh` if the edit was material).
12. Never claim tests passed unless the passing output was actually observed.
13. Never bypass, delete, weaken, skip, or rewrite tests merely to obtain a PASS.
14. Never commit, push, deploy, delete data, run destructive Git operations, or modify files outside the project unless explicitly authorized.
15. Keep worker context minimal: subagents receive only the objective, constraints, relevant context, and acceptance criteria. Require concise evidence packets in return.
16. Agent reports are evidence, not authority; the main orchestrator makes the final decision.

### Context-compaction preservation

When context is compacted or summarized, the summary MUST preserve, verbatim where possible:

- the fact that this mandatory execution protocol is in force
- the current task's acceptance criteria
- architectural decisions made so far and their rationale
- validation state (what has been verified, by whom, with which commands, and the latest PASS/FAIL/BLOCKED verdict)
- unresolved blockers

## Roles

| Agent | Model | Purpose | Tools |
|---|---|---|---|
| (main session) | Fable 5 | Requirements, architecture, task decomposition, final decisions | all |
| `explorer` | Haiku | Read-only investigation: search, trace behavior, map dependencies | Read, Grep, Glob |
| `implementer` | Sonnet 5 | Bounded, explicitly assigned code changes + targeted validation | Read, Grep, Glob, Edit, Write, Bash |
| `verifier` | Sonnet 5 | Independent inspection: tests, types, lint, domain checks → PASS/FAIL/BLOCKED | Read, Grep, Glob, Bash |

## Orchestration rules

1. **Ownership.** The main Fable 5 session owns requirements, architecture, task decomposition, and all final decisions. Subagents execute; they do not decide direction.
2. **Explore first.** Use `explorer` before planning or delegating whenever the relevant implementation is not already known from the current conversation.
3. **Delegate bounded implementation.** Hand `implementer` one concrete task at a time: objective, constraints, relevant context, and acceptance criteria — nothing more. Subagents receive only what their task needs, not the whole conversation.
4. **Always verify.** After any material code change, run `verifier` before considering the work done. Trivial changes (docs typo, single obvious line) may skip it at the orchestrator's judgment.
5. **Parallelize investigation.** Run independent `explorer` tasks concurrently when useful. Never run multiple agents that edit overlapping files concurrently — implementation on shared files is serialized.
6. **Don't delegate trivia.** One-step work the orchestrator can do directly (read a file, answer a question, fix a typo) is done inline, not delegated.
7. **Evidence over logs.** Subagents return summaries and evidence (files touched, commands run, verbatim failures), never complete tool logs.
8. **Inspect before declaring done.** The orchestrator must look at the actual diff and the verifier's evidence before declaring completion — never rely on an agent's claim alone.
9. **One repair attempt.** A failed verification permits exactly one targeted repair attempt (a new bounded task for `implementer`, then re-verify). If verification fails again, stop and report the blocker to the user.
10. **Determinism over opinion.** Prefer deterministic tests and validation (test suites, type checkers, linters, reproducible commands) over model judgment about whether code looks correct.
11. **Safety.** Preserve existing user changes. Never perform destructive Git operations (hard reset, force push, checking out over dirty files, deleting branches) at any level of the system.
