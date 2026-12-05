---
name: fix-bug
description: Run the bug pipeline (reproduce with a failing test → minimal root-cause fix → independent validation) for a reported bug.
disable-model-invocation: true
argument-hint: "<bug report: expected vs actual, steps, logs> [repo=<path>]"
---

Run a **bug job** as the orchestrator.

Bug report: $ARGUMENTS

Default target repo (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps:
1. Set up the job: create `jobs/<YYYYMMDD>-<slug>/job.md` from the template (type: bug), survey the stack into `stack.md`, and create branch `factory/<job-id>` from a clean default branch.
2. bug-reproducer → `repro.md` plus a committed failing test. If it can't reproduce the bug, **stop** and tell me what it tried and what information it needs.
3. bug-fixer → `fix.md`. The failing test must pass, and no test may be edited.
4. fix-validator → save `validation.md`. If the verdict is REJECTED, send the findings to bug-fixer and validate again. Allow at most 2 rounds, then escalate to me.
5. Update `metrics/agent-scorecard.csv`, set the status to `awaiting-human-merge`, and summarise: the root cause, the fix, test evidence, the validator's verdict, any similar issues found elsewhere, and the branch to review. Don't merge or push.
