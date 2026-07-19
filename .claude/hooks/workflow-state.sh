#!/usr/bin/env bash
# Shared state location for the Open-Roots workflow gate.
# Sourced by track-edit.sh, verify.sh, and gate-stop.sh.
#
# State lives OUTSIDE the project tree (XDG cache, keyed by project path hash)
# so it is never version-controlled and never touches application files.

WF_PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
WF_KEY=$(printf '%s' "$WF_PROJECT_DIR" | md5sum | cut -c1-12)
WF_STATE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/claude-workflow/${WF_KEY}"
mkdir -p "$WF_STATE_DIR" 2>/dev/null || true

# State files:
#   last_material_edit — epoch of most recent material (non-doc) edit
#   last_verified      — epoch of most recent successful deterministic verification
#   verifier_blocked   — present when verification is impossible; contains the reason.
#                        Allows the session to stop so BLOCKED can be reported.
#   edited_files       — material files edited since the last successful verification
