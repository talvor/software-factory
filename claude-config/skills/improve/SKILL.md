---
name: improve
description: Open an improvement job on the factory itself and start its foreman, which runs the improvement pipeline (observe across jobs → rewrite instructions in a factory worktree → check → the developer's approval).
disable-model-invocation: true
argument-hint: "[what to focus on]"
---

Open an **improvement job** on the factory itself, as the dispatcher. No project is involved. You don't run its pipeline: its foreman does, as the foreman's **Pipelines**, Improvement, says. Only I apply a proposal, with `bin/improve apply <job-id>` in my own terminal.

Focus: $ARGUMENTS

Steps (the dispatcher's **Opening a job**):
1. `bin/improve start <slug>`. It creates the job folder and a worktree of the factory on `improve/<job-id>`.
2. Write the focus in `job.md` as the request (or "no focus given"), and its `intake` Log row.
3. `bin/start-foreman <job-id>`.
4. Show `bin/jobs`.
