---
name: improve
description: Run the improvement pipeline (observe across jobs → rewrite instructions in a factory worktree → check → the developer's approval) on the factory itself.
disable-model-invocation: true
argument-hint: "[what to focus on]"
---

Run an **improvement job** on the factory itself, as the orchestrator. No project is involved.

Focus: $ARGUMENTS

Steps:
1. `bin/improve start <slug>`. It creates the job folder and a worktree of the factory on `improve/<job-id>`.
2. observer, across all jobs → save `observations.md`. If it says `RECOMMEND IMPROVEMENT: no` and I gave no focus, stop, run `bin/improve discard <job-id>`, and tell me why nothing needs changing.
3. improver → edits the worktree and writes `proposal.md`.
4. `bin/improve check <job-id>` yourself. If it fails, send the failures back to improver, at most 2 rounds. Never edit the proposal or the check yourself.
5. evaluator → grade the proposal: is each change supported by the evidence, minimal, and free of weakened safeguards? Save `evaluation.md`.
6. Present `proposal.md`, the output of `bin/improve diff <job-id>`, the check result and the evaluation for my approval (`decision-page` skill).
7. If I approve, tell me to run `bin/improve apply <job-id>` in my own terminal. If I reject it, record why in `job.md` and run `bin/improve discard <job-id>`. Never apply or merge it yourself.
