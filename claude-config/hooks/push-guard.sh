#!/usr/bin/env bash
# PreToolUse guard for Bash. Blocks every `git push` except exactly:
#   git [-C <path>] push [-u|--set-upstream] origin factory/<job-id>
# That is the one push pr-shepherd makes. The hook cannot tell which agent
# pushes. Anything else (main/master, force, +refspec, --delete, --mirror, bare `git push`,
# another remote) is refused, however it is spelled.
#
# Usage (from the frontmatter of orchestrator and pr-shepherd): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/push-guard.sh"
# Exit 2 blocks the tool call, and stderr is shown to the agent.
# A block is also logged to metrics/events.jsonl as PushGuardBlock, which
# bin/factory-check reports. Set PUSH_GUARD_NO_LOG=1 (tests do) to skip the log.
#
# Limits: it checks each command segment (split on ; & | newline and subshell
# characters) that starts with git ... push. Quoted strings and heredoc bodies
# count as data, so it doesn't look inside `sh -c "..."`, xargs, aliases or scripts. The `ask` and `deny` rules in settings.json stay
# as the second layer.

input="$(cat)"

python3 -I - "$input" <<'PY'
import json
import re
import sys

try:
    cmd = json.loads(sys.argv[1]).get("tool_input", {}).get("command", "")
except Exception:
    sys.exit(0)
if not isinstance(cmd, str):
    sys.exit(0)

PATH_ARG = r"""(?:"[^"]+"|'[^']+'|\S+)"""
IS_PUSH = re.compile(
    r"^(?:\w+=\S*\s+|env\s+)*git\s+(?:(?:-C|-c)\s+" + PATH_ARG + r"\s+|--\S+\s+)*push\b"
)
ALLOWED = re.compile(
    r"^git(?:\s+-C\s+" + PATH_ARG + r")?\s+push(?:\s+(?:-u|--set-upstream))?"
    r"\s+origin\s+factory/[A-Za-z0-9._/-]+$"
)

# Text inside heredocs and quotes is data, not a command: drop heredoc bodies and
# blank out quoted strings (so a commit message that mentions `git push` passes).
cmd = re.sub(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?\n[ \t]*\3[ \t]*(?=\n|$)", r"\1", cmd, flags=re.S)
cmd = re.sub(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'", lambda m: m.group(0)[0] + "_" + m.group(0)[0], cmd, flags=re.S)

for seg in re.split(r"[;&|\n`()]|\$\(", cmd):
    s = seg.strip()
    if IS_PUSH.match(s) and not (ALLOWED.match(s) and ".." not in s):
        sys.stderr.write(
            "push-guard: only `git push [-u] origin factory/<job-id>` is allowed "
            "(never main/master, force, +refspec, --delete or another remote). "
            f"Blocked: {s}\n"
        )
        sys.exit(2)
sys.exit(0)
PY
rc=$?

if [ "$rc" -eq 2 ] && [ -z "${PUSH_GUARD_NO_LOG:-}" ]; then
  factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
  printf '%s' "$input" \
    | python3 -I -c 'import json,sys; d=json.load(sys.stdin); d["error"]="push blocked by push-guard"; json.dump(d, sys.stdout)' 2>/dev/null \
    | python3 -I "$factory/bin/observe-event" PushGuardBlock 2>/dev/null
fi
exit "$rc"
