#!/usr/bin/env bash
# PostToolUse hook for Write/Edit/MultiEdit, wired in the foreman's frontmatter. When the saved file is the job's own
# plan.md ($CLAUDE_PROJECT_DIR/jobs/$FACTORY_JOB/plan.md, or jobs/$FACTORY_JOB/plan.md), it runs
# `bin/factory-check --plan` on the job and shows its test-writer-files lines: test-writer tasks whose Files line
# names a path path-guard's tests mode would refuse, or no backticked path. The judging rule is factory-check's.
# It judges only the plan and shows nothing else: it runs no git and starts nothing in the job's worktree or the
# project's checkout (job.md's Worktree is only the text of the place each path is judged at), so no job.md field
# can make it run a command a repository's config names.
#
# Usage (from the foreman's frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/plan-guard.sh"
# Exit 2 with one 'plan-guard: <line>' per finding on stderr, which is shown to the foreman after the save; exit 0
# (and no output) for any other file, a plan with no findings, or an unsafe or unset FACTORY_JOB. The save itself
# is never undone. The hook also sees specialists' writes, so anything without 'plan.md' in it leaves before Python runs.

input="$(cat)"
job="${FACTORY_JOB:-}"
[[ "$job" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || exit 0
case "$input" in *plan.md*) ;; *) exit 0 ;; esac

factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
# Parsed as JSON, so text inside the file content can't pose as the path.
path="$(printf '%s' "$input" | python3 -I -c '
import json, sys
p = json.load(sys.stdin).get("tool_input", {}).get("file_path")
print(p if isinstance(p, str) else "")' 2>/dev/null)" || exit 0
case "$path" in "$factory/jobs/$job/plan.md"|"jobs/$job/plan.md") ;; *) exit 0 ;; esac

# factory-check's exit status is ignored: a finding makes it exit 1.
findings="$(python3 -I -B "$factory/bin/factory-check" --plan "$job" 2>/dev/null | grep -E '^(FAIL|WARN) test-writer-files: ')"
[ -n "$findings" ] || exit 0
printf '%s\n' "$findings" | sed 's/^/plan-guard: /' >&2
exit 2
