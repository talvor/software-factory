#!/usr/bin/env bash
# Leaves only one working dispatcher: the session bin/factory started and recorded in jobs/_dispatcher/session.
# Usage (from the dispatcher's frontmatter): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/dispatcher-guard.sh" <mode>
#   pretool        PreToolUse on every tool: exit 2 (refuse) unless the payload's session_id is the recorded one.
#   session-start  SessionStart: for any other session, print why it can do nothing and to use bin/factory
#                  (a SessionStart hook can't stop a session, which is why pretool exists). Always exits 0.
# A session started by hand, or a second one, is therefore inert even when no other dispatcher runs.

mode="${1:-}"
input="$(cat)"
factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
record="$factory/jobs/_dispatcher/session"

session="$(printf '%s' "$input" | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("session_id") or "")' 2>/dev/null)" || session=""
recorded="$(sed -n 's/^session_id=//p' "$record" 2>/dev/null | head -n1)"

[ -n "$session" ] && [ -n "$recorded" ] && [ "$session" = "$recorded" ] && exit 0

why="This session is not the dispatcher that bin/factory started (jobs/_dispatcher/session records ${recorded:-no session}), so every tool call is refused. Only one dispatcher works at a time, and only bin/factory starts it: leave this session (/exit) and run bin/factory, which opens or switches to the working dispatcher."
case "$mode" in
  session-start) printf '%s\n' "$why"; exit 0 ;;
  *) printf 'dispatcher-guard: %s\n' "$why" >&2; exit 2 ;;
esac
