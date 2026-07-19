#!/usr/bin/env bash
# PostToolUse hook (matcher: Edit|Write|NotebookEdit).
# Records a "material edit" stamp when a non-documentation project file is
# modified. Documentation-only and .claude/ scaffolding edits are ignored.
# Fail-safe: every unexpected condition exits 0 so editing is never blocked.
set -u

INPUT=$(cat) || exit 0
command -v jq >/dev/null 2>&1 || exit 0

source "$(dirname "$0")/workflow-state.sh" || exit 0

FILE=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' 2>/dev/null)
[ -z "$FILE" ] && exit 0

# Only track files inside this project.
case "$FILE" in
    "$WF_PROJECT_DIR"/*) ;;
    *) exit 0 ;;
esac
REL="${FILE#"$WF_PROJECT_DIR"/}"

# Non-material paths: documentation and orchestration scaffolding.
# Limitation: a .md edit that changes executable examples or contracts is
# material per CLAUDE.md, but that distinction is not mechanically decidable —
# such edits rely on the model-directed protocol, not this gate.
case "$REL" in
    *.md|*.markdown|*.rst|*.txt|LICENSE*|docs/*|.claude/*|.gitignore|.gitattributes)
        exit 0 ;;
esac

date +%s > "$WF_STATE_DIR/last_material_edit"
printf '%s\n' "$REL" >> "$WF_STATE_DIR/edited_files"
sort -u "$WF_STATE_DIR/edited_files" -o "$WF_STATE_DIR/edited_files" 2>/dev/null
exit 0
