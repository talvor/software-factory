#!/usr/bin/env bash
# PreToolUse guard for Write/Edit/MultiEdit/NotebookEdit.
# Usage (from agent frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/path-guard.sh" <mode> <agent-name>
#   tests     -> may write test files only (common test-path conventions across languages)        (test-writer, bug-reproducer)
#   docs      -> may write docs only              (architect, api-designer, docs-maintainer)
#   no-tests  -> may write anything except tests  (bug-fixer: must not edit the failing test)
#   factory   -> may write only in jobs/ and metrics/ of the factory (orchestrator)
#   instructions -> may write instruction files in a factory improvement worktree only (improver)
# Any agent may always write inside the factory's jobs/ folder (its job output files).
# Exit 2 blocks the tool call, and stderr is shown to the agent.

mode="${1:-}"
agent="${2:-agent}"
input="$(cat)"

path="$(printf '%s' "$input" \
  | grep -oE '"(file_path|notebook_path)"[[:space:]]*:[[:space:]]*"[^"]*"' \
  | head -n1 \
  | sed -E 's/.*:[[:space:]]*"(.*)"/\1/')"

[ -z "$path" ] && exit 0

factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
case "/$path/" in */../*) echo "path-guard: paths containing '..' are not allowed" >&2; exit 2 ;; esac
case "$path" in
  "$factory"/jobs/*|jobs/*) exit 0 ;;
esac

is_test() {
  printf '%s' "$1" | grep -Eq \
    '(^|/)(tests?|__tests__|specs?|e2e|testing)/|[._-](test|spec)s?\.[A-Za-z0-9]+$|(^|/)test_[^/]*$|(Test|Tests|Spec)\.[A-Za-z0-9]+$'
}
is_doc() {
  printf '%s' "$1" | grep -Eq \
    '\.(md|mdx|txt|adoc)$|(^|/)docs?/|(^|/)(adr|adrs|runbooks?)/|openapi\.(ya?ml|json)$'
}
block() {
  printf '%s' "$input" | AGENT="$agent" python3 -I -c 'import json,os,sys; d=json.load(sys.stdin); d.setdefault("agent_type", os.environ["AGENT"]); d["error"]="write blocked by path-guard"; json.dump(d, sys.stdout)' 2>/dev/null \
    | python3 -I "$factory/bin/observe-event" PathGuardBlock 2>/dev/null
  echo "path-guard: $agent is not allowed to write '$path' ($1). Write your output to the job folder instead, or report what needs changing." >&2
  exit 2
}

case "$mode" in
  tests)    is_test "$path" || block "test files only" ;;
  docs)     is_doc  "$path" || block "documentation only" ;;
  no-tests) is_test "$path" && block "test files are off-limits; the failing test is the referee" ;;
  instructions)
    case "$path" in
      "$factory"/worktrees/.factory/*/claude-config/agents/*.md|"$factory"/worktrees/.factory/*/claude-config/skills/*/SKILL.md|"$factory"/worktrees/.factory/*/CLAUDE.md) ;;
      *) block "only instruction files in an improvement worktree" ;;
    esac ;;
  factory)
    case "$path" in
      "$factory"/metrics/*|metrics/*) exit 0 ;;
      *) block "the orchestrator delegates code changes to subagents" ;;
    esac ;;
  *) exit 0 ;;
esac
exit 0
