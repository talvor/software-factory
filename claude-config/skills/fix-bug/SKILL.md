---
name: fix-bug
description: Open a bug job and start its foreman, which runs the bug pipeline (reproduce with a failing test → minimal root-cause fix → independent validation → PR and CI → merge gate).
disable-model-invocation: true
argument-hint: "<bug report: expected vs actual, steps, logs> project=<name|path>"
---

Open a **bug job** as the dispatcher. You don't run its pipeline: its foreman does, as the foreman's **Pipelines**, Bug, says, from the reproduction through pr-shepherd's PR and CI stage to the merge gate.

Bug report: $ARGUMENTS

Steps (the dispatcher's **Opening a job**):
1. Find the project the report names and check it with `bin/project resolve <name|path>`. If it isn't registered, refuse the job and tell me to register it with `bin/project add <path>`. If no project is named, ask me.
2. `bin/new-job bug <slug> --project <name|path>`.
3. Write the bug report in `job.md`, verbatim, and its `intake` Log row.
4. `bin/start-foreman <job-id>`.
5. Show `bin/jobs`.
