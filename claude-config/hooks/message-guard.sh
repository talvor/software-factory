#!/usr/bin/env bash
# PreToolUse guard for SendMessage, wired in the foreman's frontmatter. Allows exactly one message: the dispatcher
# nudge, sent to factory-dispatcher with the text
#   job `<FACTORY_JOB>`: reread `foreman.state`
# Every recipient field present (to, recipient) must be exactly factory-dispatcher, and at least one present; every
# message field present (message, content) must be exactly that text, and at least one present; type, if present,
# must be message; summary is ignored. FACTORY_JOB must be a safe job id. The rule holds for every caller under
# the foreman's hook (its specialists too), whatever its agent_type, so work is never sent by message: it comes
# back as a report.
#
# Usage (from the foreman's frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/message-guard.sh"
# Exit 2 blocks the tool call, and stderr (which never repeats the message text) is shown to the agent.
# It fails closed: an unparseable payload, or any failure of the check itself, refuses the call.
# A block is also logged to metrics/events.jsonl as MessageGuardBlock (target: the recipient), which
# bin/factory-check reports. A failed log write still refuses.

input="$(cat)"

python3 -I - "$input" <<'PY'
import json
import os
import re
import sys

DISPATCHER = "factory-dispatcher"
job = os.environ.get("FACTORY_JOB", "")
safe = bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", job)) and ".." not in job
nudge = f"job `{job}`: reread `foreman.state`" if safe else "job `<job-id>`: reread `foreman.state`"


def refuse(why):
    print(f"message-guard: only SendMessage to {DISPATCHER} with exactly: {nudge} is allowed. Blocked: {why}",
          file=sys.stderr)
    sys.exit(2)


try:
    data = json.loads(sys.argv[1])
    tool_input = data["tool_input"]
except Exception:
    refuse("cannot parse the SendMessage call")
if not isinstance(tool_input, dict):
    refuse("cannot parse the SendMessage call")
if not safe:
    refuse("FACTORY_JOB is unset or not a safe job id")
recipients = [tool_input[key] for key in ("to", "recipient") if key in tool_input]
if not recipients or any(value != DISPATCHER for value in recipients):
    refuse(f"the recipient is not {DISPATCHER}")
messages = [tool_input[key] for key in ("message", "content") if key in tool_input]
if not messages or any(value != nudge for value in messages):
    refuse("the message is not the nudge for this job")
if "type" in tool_input and tool_input["type"] != "message":
    refuse("the message type is not 'message'")
sys.exit(0)
PY
rc=$?
[ "$rc" -eq 0 ] || rc=2

if [ "$rc" -eq 2 ]; then
  factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
  # An unparseable payload is logged as a bare SendMessage event, so every refusal leaves one row.
  printf '%s' "$input" \
    | python3 -I -c '
import json, sys
try:
    d = json.load(sys.stdin)
    assert isinstance(d, dict) and isinstance(d.get("tool_input", {}), dict)
except Exception:
    d = {"tool_name": "SendMessage"}
d["error"] = "SendMessage blocked by message-guard"
json.dump(d, sys.stdout)' 2>/dev/null \
    | python3 -I "$factory/bin/observe-event" MessageGuardBlock 2>/dev/null
fi
exit "$rc"
