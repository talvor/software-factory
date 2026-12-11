#!/usr/bin/env bash
# PreToolUse guard for Bash. Blocks every `git push` except exactly:
#   git [-C <path>] push [-u|--set-upstream] origin factory/<job-id>
# made by agent_type pr-shepherd. That is the one push pr-shepherd makes. When FACTORY_JOB is set, <job-id>
# must be exactly $FACTORY_JOB, so one job's pr-shepherd can't push another job's branch. Any other caller
# (orchestrator, dispatcher, foreman, another specialist, or no agent_type) and anything else (main/master,
# force, +refspec, --delete, --mirror, bare `git push`, another remote, or any other spelling) is refused.
# The command is split into words as the shell would, so a push is recognised whatever comes before it
# (command, exec, time, !, {, if, sudo, eval, a git path, git options, a variable holding git) and however
# its words are quoted or escaped.
#
# Usage (from the frontmatter of orchestrator, foreman and pr-shepherd): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/push-guard.sh"
# Exit 2 blocks the tool call, and stderr is shown to the agent.
# A block is also logged to metrics/events.jsonl as PushGuardBlock, which
# bin/factory-check reports. Set PUSH_GUARD_NO_LOG=1 (tests do) to skip the log.
#
# Limits: it checks each command segment (split on ; & | ( ) < > and newline) for a word `push` after a
# git-like word. A whole quoted string and a heredoc body count as data, so it doesn't look inside
# `sh -c "..."`, `bash -c '...'`, xargs input, aliases, git aliases or scripts. The `ask` and `deny` rules in
# settings.json stay as the second layer.

input="$(cat)"

python3 -I - "$input" <<'PY'
import json
import os
import re
import shlex
import sys

try:
    data = json.loads(sys.argv[1])
    cmd = data.get("tool_input", {}).get("command", "")
except Exception:
    sys.exit(0)
if not isinstance(cmd, str):
    sys.exit(0)
caller = data.get("agent_type") or ""
job = os.environ.get("FACTORY_JOB", "")

BRANCH = re.compile(r"factory/" + (re.escape(job) if job else r"[A-Za-z0-9._/-]+"))
OPERATORS = "();<>|&\n"


def allowed(words):
    """True only for exactly: git [-C <path>] push [-u|--set-upstream] origin factory/<job>."""
    rest = list(words)
    if rest[:1] != ["git"]:
        return False
    rest = rest[1:]
    if rest[:1] == ["-C"] and len(rest) > 1:
        rest = rest[2:]
    if rest[:1] != ["push"]:
        return False
    rest = rest[1:]
    if rest[:1] in (["-u"], ["--set-upstream"]):
        rest = rest[1:]
    return (len(rest) == 2 and rest[0] == "origin" and BRANCH.fullmatch(rest[1]) is not None
            and not any(".." in w for w in words))


def refuse(message):
    sys.stderr.write(f"push-guard: {message}\n")
    sys.exit(2)


# Heredoc bodies are data, not commands: drop them.
cmd = re.sub(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?\n[ \t]*\3[ \t]*(?=\n|$)", r"\1", cmd, flags=re.S)
# Split into words as the shell would (quotes and escapes removed, so "git", 'push', pu''sh and p\ush are plain
# words again), with operators and newlines as their own tokens. A quoted string stays one word, so a commit
# message that mentions `git push` is not a push.
lexer = shlex.shlex(cmd, posix=True, punctuation_chars=OPERATORS)
lexer.whitespace = " \t\r"
lexer.whitespace_split = True
try:
    tokens = list(lexer)
except ValueError:  # unbalanced quotes: can't tell words apart, so refuse anything that mentions push
    if re.search(r"push", cmd):
        refuse("cannot parse this command (unbalanced quotes) and it mentions push. Blocked.")
    sys.exit(0)

segments, current = [], []
for token in tokens:
    if token and all(c in OPERATORS for c in token):
        segments.append(current)
        current = []
    else:
        current.append(token)
segments.append(current)

def gitlike(word):
    """git by any path, or an expansion ($g, `...`) that could hold it."""
    return os.path.basename(word.strip("`$(){}")) == "git" or "$" in word or "`" in word


for words in segments:
    # A word `push` (after the shell's quote removal) that comes after a git-like word is a push, whatever else
    # comes before it: command, exec, time, !, {, if, sudo, eval, a git path, git options or a variable.
    if not any(w.strip("`$(){}") == "push" and any(gitlike(v) for v in words[:i]) for i, w in enumerate(words)):
        continue
    shown = " ".join(words)
    if caller != "pr-shepherd":
        refuse(f"only pr-shepherd pushes, not {caller or 'a caller with no agent_type'}. Blocked: {shown}")
    if not allowed(words):
        branch = f"factory/{job}" if job else "factory/<job-id>"
        refuse(f"only the plain `git [-C <path>] push [-u] origin {branch}` is allowed (never main/master, force, "
               f"+refspec, --delete, another job's branch, another remote, or any other spelling). Blocked: {shown}")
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
