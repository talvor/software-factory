#!/usr/bin/env bash
# PreToolUse guard for Write/Edit/MultiEdit/NotebookEdit.
# Usage (from agent frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/path-guard.sh" <mode> <agent-name>
#   code      -> may write any file in a project job worktree        (implementer, refactorer)
#   tests     -> may write test files only, in a project job worktree (common test-path conventions across languages)  (test-writer, bug-reproducer)
#   docs      -> may write docs only, in a project job worktree      (architect, api-designer, docs-maintainer)
#   no-tests  -> may write anything except tests, in a project job worktree  (bug-fixer: must not edit the failing test; pr-shepherd: must not edit tests to get CI passing)
#   factory   -> the orchestrator may write only in jobs/ and metrics/ of the factory. This hook also runs
#                on specialists' writes, which it leaves to the specialist's own hook.
#   instructions -> may write instruction files in a factory improvement worktree only (improver)
# A project job worktree is <factory>/worktrees/<project>/<job-id>/..., where <project> is not .factory.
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
    '(^|/)(tests?|__tests__|specs?|e2e|testing)/|[._-](test|spec)s?\.[A-Za-z0-9]+$|[._-](test|spec)s?$|(^|/)test_[^/]*$|(Test|Tests|Spec)\.[A-Za-z0-9]+$'
}
is_doc() {
  printf '%s' "$1" | grep -Eq \
    '\.(md|mdx|txt|adoc)$|(^|/)docs?/|(^|/)(adr|adrs|runbooks?)/|openapi\.(ya?ml|json)$'
}
in_job_worktree() {
  case "$1" in "$factory"/worktrees/*) ;; *) return 1 ;; esac
  # <project>/<job-id>/<file>. Project names never start with '.', which excludes .factory and '.' segments.
  printf '%s' "${1#"$factory"/worktrees/}" | grep -Eq '^[A-Za-z0-9_][A-Za-z0-9._-]*/[A-Za-z0-9_][A-Za-z0-9._-]*/.'
}
block() {
  printf '%s' "$input" | AGENT="$agent" python3 -I -c 'import json,os,sys; d=json.load(sys.stdin); d.setdefault("agent_type", os.environ["AGENT"]); d["error"]="write blocked by path-guard"; json.dump(d, sys.stdout)' 2>/dev/null \
    | python3 -I "$factory/bin/observe-event" PathGuardBlock 2>/dev/null
  echo "path-guard: $agent is not allowed to write '$path' ($1). Write your output to the job folder instead, or report what needs changing." >&2
  exit 2
}

case "$mode" in
  code|tests|docs|no-tests) in_job_worktree "$path" || block "only files in a project job worktree" ;;
esac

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
    # Parsed as JSON so that file content in the payload can't pose as the caller. Unparseable input stays blocked.
    caller="$(printf '%s' "$input" | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("agent_type") or "")' 2>/dev/null)" || caller=""
    [ -n "$caller" ] && [ "$caller" != orchestrator ] && exit 0
    case "$path" in
      "$factory"/metrics/*|metrics/*) exit 0 ;;
      *) block "the orchestrator delegates code changes to specialists" ;;
    esac ;;
  *) exit 0 ;;
esac
exit 0
