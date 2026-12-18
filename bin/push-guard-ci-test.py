#!/usr/bin/env python3
# bin/test: source-only (needs claude-config/)
"""Test the push guard hook for the pr-shepherd job: read-only CI commands and `gh pr create` pass,
and pushes to main or master and force pushes stay blocked, also when chained after a CI command.
usage: push-guard-ci-test.py        exit 1 if any case fails

The existing bin/push-guard-test keeps its own cases. Feeds claude-config/hooks/push-guard.sh the JSON
a PreToolUse hook receives and checks the exit code (0 allows, 2 blocks).
Logging is switched off, so it writes nothing."""
import json, os, subprocess, sys

root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
GUARD = os.path.join(root, "claude-config", "hooks", "push-guard.sh")
JOB = "20261209-x"

ALLOW = [
    # criterion 34: read-only CI commands
    "gh pr checks",
    "gh pr checks 24",
    "gh pr checks 24 --required",
    "gh pr checks 24 --watch",
    "gh pr checks --json name,state,bucket",
    "gh pr view 24 --json statusCheckRollup,headRefOid",
    "gh pr view --json url",
    "gh run list --branch factory/" + JOB + " --json databaseId,status,conclusion,headSha",
    "gh run view 123456 --log-failed",
    "gh run view 123456 --log-failed | tail -n 100",
    "gh run view 123456 --json jobs",
    # criterion 8, 11, 28: PR commands are not pushes
    f"gh pr create --base main --head factory/{JOB} --title 'Add a thing' --body-file summary.md",
    "gh pr edit --body-file summary.md",
    # criterion 10: the one push stays allowed, alone and after a CI command
    f"git push -u origin factory/{JOB}",
    f"git push origin factory/{JOB}",
    f"gh pr checks 24 && git push origin factory/{JOB}",
    f"gh run view 1 --log-failed | tail -n 100; git push origin factory/{JOB}",
    f"git push -u origin factory/{JOB} && gh pr checks 24",
]
BLOCK = [
    # criterion 10 and 34: main, master and force pushes stay blocked
    "git push origin main",
    "git push origin master",
    "git push -u origin main",
    f"git push --force origin factory/{JOB}",
    f"git push -f origin factory/{JOB}",
    f"git push --force-with-lease origin factory/{JOB}",
    f"git push origin +factory/{JOB}",
    f"git push origin factory/{JOB}:main",
    f"git push --delete origin factory/{JOB}",
    # blocked when chained after a read-only CI command
    "gh pr checks 24 && git push origin main",
    "gh pr checks 24; git push origin master",
    "gh pr checks 24 || git push -f origin main",
    f"gh pr checks 24 && git push --force origin factory/{JOB}",
    f"gh run view 1 --log-failed | tail -n 100 && git push origin main",
    f"gh run view 1 --log-failed\ngit push -f origin factory/{JOB}",
    f"gh pr view --json url; git push origin factory/{JOB}:main",
    f"gh pr create --base main --head factory/{JOB} --title t --body-file summary.md && git push origin main",
    # blocked when a CI command is chained after the bad push
    "git push origin main && gh pr checks 24",
]

failed = 0


def exit_code(command):
    # Every case is pr-shepherd's own command (the only agent_type allowed to push), with no FACTORY_JOB.
    payload = json.dumps({"tool_name": "Bash", "agent_type": "pr-shepherd", "tool_input": {"command": command}})
    env = {k: v for k, v in os.environ.items() if k != "FACTORY_JOB"}
    done = subprocess.run(["bash", GUARD], input=payload, capture_output=True, text=True,
                          env={**env, "PUSH_GUARD_NO_LOG": "1"})
    return done.returncode


def case(want, command):
    global failed
    got = exit_code(command)
    ok = got == want
    failed += not ok
    shown = command.replace("\n", "\\n")
    print(f"{'ok  ' if ok else 'FAIL'} {'allow' if want == 0 else 'block'}: {shown}" + ("" if ok else f" (exit {got})"))


if not os.path.isfile(GUARD):
    sys.exit(f"push-guard-ci-test: {GUARD} does not exist")
for command in ALLOW:
    case(0, command)
for command in BLOCK:
    case(2, command)
print(f"push-guard-ci-test: {'FAILED' if failed else 'OK'} ({len(ALLOW)} allowed, {len(BLOCK)} blocked)")
sys.exit(1 if failed else 0)
