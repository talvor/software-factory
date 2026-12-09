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
5. Save `summary.md` (before evidence is the failing test, after evidence the same test passing). It is the PR body.
6. pr-shepherd → `ci.md`, following the orchestrator's **PR and CI** section: it pushes `factory/<job-id>`, opens the PR and watches its CI checks, and its first line is the verdict. If it added commits, fix-validator validates only that range (`validation-ci.md`). Rejected findings go back to bug-fixer within the limit of 2 rounds, then escalate to me.
7. Set the status to `awaiting-human-merge` and show the gate page with: the PR URL (or "no PR: <reason>"), the CI verdict and final CI check results (`CI: NO CI` and `CI: PENDING` are not green), any commits pr-shepherd added, the root cause, the fix, test evidence, the validator's verdicts, any similar issues found elsewhere, and the branch to review. Don't merge.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Assessment** steps.
