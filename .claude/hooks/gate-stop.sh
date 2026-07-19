#!/usr/bin/env bash
# Stop hook: blocks a normal completion claim when material files were edited
# after the last successful deterministic verification.
#
# Loop safety:  exits 0 immediately when stop_hook_active is true, so the gate
#               fires at most once per stop attempt chain — never an infinite loop.
# BLOCKED path: if verify.sh --blocked was recorded, the gate allows the stop so
#               the BLOCKED verdict can be reported without repeated runs.
# Fail-safe:    any unexpected condition (missing jq, unreadable state) allows
#               the stop rather than trapping the session.
set -u

INPUT=$(cat) || exit 0
command -v jq >/dev/null 2>&1 || exit 0

STOP_ACTIVE=$(printf '%s' "$INPUT" | jq -r '.stop_hook_active // false' 2>/dev/null)
[ "$STOP_ACTIVE" = "true" ] && exit 0

source "$(dirname "$0")/workflow-state.sh" || exit 0

EDIT_TS=$(cat "$WF_STATE_DIR/last_material_edit" 2>/dev/null || echo "")
[ -z "$EDIT_TS" ] && exit 0                      # no material edits ever

if [ -f "$WF_STATE_DIR/verifier_blocked" ]; then
    exit 0                                        # BLOCKED is reportable; let it stop
fi

VERIFIED_TS=$(cat "$WF_STATE_DIR/last_verified" 2>/dev/null || echo 0)
case "$VERIFIED_TS$EDIT_TS" in *[!0-9]*) exit 0 ;; esac   # corrupt state → fail open

if [ "$VERIFIED_TS" -ge "$EDIT_TS" ]; then
    exit 0                                        # verified after the latest edit
fi

FILES=$(head -c 500 "$WF_STATE_DIR/edited_files" 2>/dev/null | tr '\n' ' ')
jq -n --arg files "${FILES:-unknown}" '{
  decision: "block",
  reason: ("Material files were edited after the last deterministic verification (edited: " + $files + "). Before claiming completion: (1) invoke the verifier agent, or for trivial edits run `bash .claude/hooks/verify.sh` directly — the stamp is only written when the checks actually pass; (2) if verification is impossible, record it with `bash .claude/hooks/verify.sh --blocked \"<reason>\"` and report BLOCKED to the user. This gate fires once per stop attempt and will not loop.")
}'
exit 0
