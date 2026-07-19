#!/usr/bin/env bash
# Deterministic verification runner for Open-Roots.
#
# Detects and runs the project's deterministic checks (tests, lint,
# type checks). Writes the verification stamp that gate-stop.sh requires
# ONLY when every detected check exits 0 — a claim of "tests passed" cannot
# produce the stamp; only actually passing checks can.
#
# Usage:
#   bash .claude/hooks/verify.sh                  run checks, stamp on success
#   bash .claude/hooks/verify.sh --blocked "why"  record that verification is
#                                                 impossible (env broken, tooling
#                                                 missing) so a BLOCKED verdict
#                                                 can be reported and the session
#                                                 can stop without looping.
set -u

source "$(dirname "$0")/workflow-state.sh" || {
    echo "verify.sh: cannot resolve workflow state dir" >&2
    exit 1
}
cd "$WF_PROJECT_DIR" || exit 1

if [ "${1:-}" = "--blocked" ]; then
    REASON="${2:-no reason given}"
    { date +%s; printf '%s\n' "$REASON"; } > "$WF_STATE_DIR/verifier_blocked"
    echo "verify.sh: recorded BLOCKED state: $REASON"
    echo "verify.sh: the Stop gate will now allow the session to stop so the blocker can be reported."
    exit 0
fi

FAILURES=0
RAN=0

run_check() {
    RAN=1
    echo "verify.sh: running: $*"
    if "$@"; then
        echo "verify.sh: PASS: $*"
    else
        echo "verify.sh: FAIL (exit $?): $*"
        FAILURES=$((FAILURES + 1))
    fi
}

# --- Check detection (extend as the codebase grows) ---------------------------

if [ -f package.json ] && command -v npm >/dev/null 2>&1; then
    for script in test lint typecheck; do
        CMD=$(jq -r --arg s "$script" '.scripts[$s] // empty' package.json 2>/dev/null)
        if [ -n "$CMD" ] && ! printf '%s' "$CMD" | grep -qi 'no test specified'; then
            run_check npm run --silent "$script"
        fi
    done
fi

# Bare pytest only when the project defines no `make test` (which is the
# canonical runner and uses the project venv). Prefer the venv's pytest so a
# stray host-level pytest without the project's packages can't cause false FAILs.
if ! { [ -f Makefile ] && grep -qE '^test:' Makefile; }; then
    if [ -x .venv/bin/pytest ]; then
        run_check .venv/bin/pytest -q
    elif { [ -f pyproject.toml ] || [ -f pytest.ini ] || [ -d tests ]; } \
            && command -v pytest >/dev/null 2>&1; then
        run_check pytest -q
    fi
fi

if [ -f Makefile ]; then
    for target in test lint check; do
        if grep -qE "^${target}:" Makefile; then
            run_check make "$target"
        fi
    done
fi

if [ -f Cargo.toml ] && command -v cargo >/dev/null 2>&1; then
    run_check cargo test --quiet
fi

if [ -f go.mod ] && command -v go >/dev/null 2>&1; then
    run_check go test ./...
fi

# --- Verdict ------------------------------------------------------------------

if [ "$FAILURES" -gt 0 ]; then
    echo "verify.sh: $FAILURES check(s) FAILED — no verification stamp written."
    exit 1
fi

if [ "$RAN" -eq 0 ]; then
    echo "verify.sh: WARNING: no deterministic checks detected in this project yet."
    echo "verify.sh: stamping verification with a NO-CHECKS marker. Add tests/lint so this gate has teeth."
    printf 'no-checks-detected\n' > "$WF_STATE_DIR/last_verified_note"
else
    rm -f "$WF_STATE_DIR/last_verified_note"
fi

date +%s > "$WF_STATE_DIR/last_verified"
rm -f "$WF_STATE_DIR/verifier_blocked" "$WF_STATE_DIR/edited_files"
echo "verify.sh: verification stamp written."
exit 0
