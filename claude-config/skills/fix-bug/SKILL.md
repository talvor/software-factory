---
name: fix-bug
description: Run the bug pipeline (reproduce with a failing test → minimal root-cause fix → independent validation) for a reported bug.
disable-model-invocation: true
argument-hint: "<bug report: expected vs actual, steps, logs> [project=<name|path>]"
---

Run a **bug job** as the orchestrator.

Bug report: $ARGUMENTS

Default project (from bin/factory): !`echo "${FACTORY_PROJECT:-<none set>}"`

Steps:
1. Set up the job: open the job with `bin/new-job bug <slug> --project <name|path>` (refuse if the project isn't registered), then survey the stack of the new worktree into `stack.md` and install dependencies there.
2. bug-reproducer → `repro.md` plus a committed failing test. If it can't reproduce the bug, **stop** and tell me what it tried and what information it needs.
3. bug-fixer → `fix.md`. The failing test must pass, and no test may be edited.
4. fix-validator → save `validation.md`. If the verdict is REJECTED, send the findings to bug-fixer and validate again. Allow at most 2 rounds, then escalate to me.
5. Set the status to `awaiting-human-merge`, save `summary.md` (before evidence is the failing test, after evidence the same test passing), then push `factory/<job-id>` and open a PR with it as the body (the orchestrator's "Summary and PR" and "Push and PR" steps name the summary skill and the PR rules), and show it on the gate page with: the PR URL (or "no PR: <reason>"), the root cause, the fix, test evidence, the validator's verdict, any similar issues found elsewhere, and the branch to review. Don't merge.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Assessment** steps.
