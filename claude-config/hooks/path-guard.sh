#!/usr/bin/env bash
# PreToolUse guard for Write/Edit/MultiEdit/NotebookEdit.
# Usage (from agent frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/path-guard.sh" <mode> <agent-name>
#   code      -> may write any file in a project job worktree        (implementer, refactorer)
#   tests     -> may write test files only, in a project job worktree (common test-path conventions across languages)  (test-writer, bug-reproducer)
#   docs      -> may write docs only, in a project job worktree      (architect, api-designer, docs-maintainer)
#   no-tests  -> may write anything except tests, in a project job worktree  (bug-fixer: must not edit the failing test; pr-shepherd: must not edit tests to get CI passing)
#   factory   -> restricts the dispatcher, a foreman and a caller with no agent_type:
#                  dispatcher: only jobs/_intake/, jobs/<id>/instructions.md, and jobs/<id>/job.md while no
#                    foreman owns it (no foreman.session, or foreman.state has a non-empty finished=), and only
#                    in a job whose job.md already exists (it never creates a job);
#                  foreman: only jobs/$FACTORY_JOB/ and metrics/, and nothing at all without FACTORY_JOB;
#                  no agent_type: as a foreman when FACTORY_JOB is set (a resumed foreman reports none),
#                    otherwise as the dispatcher;
#                  orchestrator (retired): nothing.
#                This hook also runs on specialists' writes (any other agent_type), which it leaves to the
#                specialist's own hook.
#   instructions -> may write instruction files in a factory improvement worktree only (improver)
# A project job worktree is <factory>/worktrees/<project>/<job-id>/..., where <project> is not .factory.
# code and tests may also write scratch files, whatever their names (never inside the factory root):
#   - in the caller's own session scratchpad, <realpath /tmp>/claude-<uid>/<one folder>/<session_id>/scratchpad/...,
#     where session_id is the payload's and uuid-shaped. Inside the per-user Claude temp area /tmp/claude-<uid>/
#     (either spelling) that is the only writable place, whatever TMPDIR is: equal to the area, holding it (as /tmp
#     does) or inside it;
#   - under TMPDIR, outside that area, when TMPDIR is absolute, not /, and its real path is in /tmp, /var/tmp or
#     /var/folders (or their /private/ spellings).
#   Paths are compared after resolving links in the part that exists, so a link can't lead out of either place.
#   The area, session-folder and factory-root checks ignore letter case on every file system (macOS ignores it),
#   so /tmp/CLAUDE-<uid>/... is inside the area on Linux too.
# Any agent may always write inside the factory's jobs/ folder (its job output files). When FACTORY_JOB is set,
# that narrows to jobs/$FACTORY_JOB/, where instructions.md, foreman.session and foreman.state are refused:
# their writers are the dispatcher, bin/start-foreman and bin/foreman-state.
# Exit 2 blocks the tool call, and stderr is shown to the agent.
# A block is also logged to metrics/events.jsonl as PathGuardBlock, which bin/factory-check reports. Set
# PATH_GUARD_NO_LOG=1 to skip the log: bin/factory-check does, when it asks this hook for a verdict on a plan's paths.

mode="${1:-}"
agent="${2:-agent}"
input="$(cat)"
job="${FACTORY_JOB:-}"

path="$(printf '%s' "$input" \
  | grep -oE '"(file_path|notebook_path)"[[:space:]]*:[[:space:]]*"[^"]*"' \
  | head -n1 \
  | sed -E 's/.*:[[:space:]]*"(.*)"/\1/')"

[ -z "$path" ] && exit 0

factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
case "/$path/" in */../*) echo "path-guard: paths containing '..' are not allowed" >&2; exit 2 ;; esac
# Paths are compared as strings, so only one spelling of each path may pass: no '.' segments and no '//'.
case "/$path/" in */./*) echo "path-guard: paths containing a '.' segment are not allowed; write the plain path" >&2; exit 2 ;; esac
case "$path/" in *//*) echo "path-guard: paths containing '//' are not allowed; write the plain path" >&2; exit 2 ;; esac

# True if the path is in the job folders this caller may write: all of jobs/, or only jobs/$FACTORY_JOB/ (less
# the files other writers own) when FACTORY_JOB is set. An unsafe FACTORY_JOB allows no job folder.
in_jobs() {
  local rel="${path#"$factory"/}"
  if [ -z "$job" ]; then
    case "$rel" in jobs/*) return 0 ;; *) return 1 ;; esac
  fi
  [[ "$job" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || return 1
  case "$rel" in
    "jobs/$job/instructions.md"|"jobs/$job/foreman.session"|"jobs/$job/foreman.state") return 1 ;;
    "jobs/$job/"*) return 0 ;;
    *) return 1 ;;
  esac
}
in_metrics() {
  case "$path" in "$factory"/metrics/*|metrics/*) return 0 ;; *) return 1 ;; esac
}
# True if the dispatcher may write the path: jobs/_intake/, any job's instructions.md, or a job's job.md while
# no foreman owns it (no foreman.session yet, or foreman.state records finished).
dispatcher_may() {
  case "$path" in /*) case "$path" in "$factory"/*) ;; *) return 1 ;; esac ;; esac
  local rel="${path#"$factory"/}" id file
  case "$rel" in jobs/_intake/?*) return 0 ;; esac
  [[ "$rel" =~ ^jobs/([A-Za-z0-9][A-Za-z0-9._-]*)/(instructions\.md|job\.md)$ ]] || return 1
  id="${BASH_REMATCH[1]}"; file="${BASH_REMATCH[2]}"
  # Only a job that bin/new-job or bin/improve start opened: the dispatcher never creates a job folder or job.md.
  [ -f "$factory/jobs/$id/job.md" ] || return 1
  [ "$file" = instructions.md ] && return 0
  [ -e "$factory/jobs/$id/foreman.session" ] || return 0
  grep -Eq '^finished=.+' "$factory/jobs/$id/foreman.state" 2>/dev/null
}
if [ "$mode" != factory ] && in_jobs; then exit 0; fi

# True if a code or tests caller may write the path as a scratch file (see the header). One Python call parses the
# payload, resolves the path and decides; it prints allow or nothing.
read -r -d '' scratch_py <<'PY' || true
import json, os, re, sys
path, factory, tmpdir = sys.argv[1:4]
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
try:
    data = json.load(sys.stdin)
    given = (data.get("tool_input") or {}).get("file_path") or (data.get("tool_input") or {}).get("notebook_path")
except Exception:
    sys.exit(0)
if given != path:  # the parsed path must be the one the checks above saw, so file content can't pose as it
    sys.exit(0)

# Places are compared ignoring letter case on every file system, as macOS ignores it, so the verdicts are the same
# on macOS and Linux.
def within(child, area):
    return child.casefold().startswith(area.casefold().rstrip("/") + "/")

def at_or_within(child, area):
    return child.casefold() == area.casefold() or within(child, area)

real = os.path.realpath(path)
if at_or_within(real, os.path.realpath(factory)):
    sys.exit(0)
# The per-user Claude temp area, in every spelling of the system temp directory. Inside it only the caller's own
# scratchpad is writable, whatever TMPDIR is (equal to the area, holding it or inside it).
areas = {t + f"/claude-{os.getuid()}" for t in (os.path.realpath("/tmp"), "/tmp", "/private/tmp")}
if any(at_or_within(real, area) for area in areas):
    sid = data.get("session_id")
    if isinstance(sid, str) and re.fullmatch(UUID, sid) and any(re.fullmatch(
            re.escape(area) + r"/[^/]+/" + re.escape(sid) + r"/scratchpad/.+", real) for area in areas):
        print("allow")  # the caller's own scratchpad, spelled exactly
    sys.exit(0)
if not tmpdir or not os.path.isabs(tmpdir):
    sys.exit(0)
temp = os.path.realpath(tmpdir)
systems = [os.path.realpath(p) for p in ("/tmp", "/private/tmp", "/var/tmp", "/private/var/tmp", "/var/folders", "/private/var/folders")]
if temp == "/" or not any(at_or_within(temp, s) for s in systems):
    sys.exit(0)
if within(real, temp):
    print("allow")
PY
scratch_ok() {
  case "$path" in /*) ;; *) return 1 ;; esac
  [ "$(printf '%s' "$input" | python3 -I -c "$scratch_py" "$path" "$factory" "${TMPDIR:-}" 2>/dev/null)" = allow ]
}
if [ "$mode" = code ] || [ "$mode" = tests ]; then scratch_ok && exit 0; fi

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
  if [ -z "${PATH_GUARD_NO_LOG:-}" ]; then
    printf '%s' "$input" | AGENT="$agent" python3 -I -c 'import json,os,sys; d=json.load(sys.stdin); d.setdefault("agent_type", os.environ["AGENT"]); d["error"]="write blocked by path-guard"; json.dump(d, sys.stdout)' 2>/dev/null \
      | python3 -I "$factory/bin/observe-event" PathGuardBlock 2>/dev/null
  fi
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
      "$factory"/worktrees/.factory/*/claude-config/agents/*.md|"$factory"/worktrees/.factory/*/claude-config/skills/*/SKILL.md) ;;
      *) block "only instruction files in an improvement worktree" ;;
    esac ;;
  factory)
    # Parsed as JSON so that file content in the payload can't pose as the caller. Unparseable input stays blocked.
    caller="$(printf '%s' "$input" | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("agent_type") or "")' 2>/dev/null)" || caller=""
    case "$caller" in
      "") if [ -n "$job" ]; then caller=foreman; else caller=dispatcher; fi ;;
      orchestrator|foreman|dispatcher) ;;
      *) exit 0 ;;
    esac
    case "$caller" in
      dispatcher)
        dispatcher_may || block "the dispatcher writes only jobs/_intake/, a job's instructions.md, and a job's job.md while no foreman owns it (none started, or foreman.state says finished)" ;;
      foreman)
        [ -n "$job" ] || block "no FACTORY_JOB is set, so a foreman may write nothing"
        in_jobs || in_metrics || block "a foreman writes only in jobs/$job/ (never instructions.md, foreman.session or foreman.state; use bin/foreman-state) and metrics/" ;;
      *) block "the orchestrator is retired; start the factory with bin/factory" ;;
    esac ;;
  *) exit 0 ;;
esac
exit 0
