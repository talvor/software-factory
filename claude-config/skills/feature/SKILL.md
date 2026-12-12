---
name: feature
description: Open a feature job and start its foreman, which runs the feature pipeline (spec → design → plan → build and tests → review → docs → PR and CI → merge gate).
disable-model-invocation: true
argument-hint: "<request text> project=<name|path>"
---

Open a **feature job** as the dispatcher. You don't run its pipeline: its foreman does, as the foreman's **Pipelines**, Feature, says, from the spec through pr-shepherd's PR and CI stage to the merge gate.

Request: $ARGUMENTS

Steps (the dispatcher's **Opening a job**):
1. Find the project the request names and check it with `bin/project resolve <name|path>`. If it isn't registered, refuse the job and tell me to register it with `bin/project add <path>`. If no project is named, ask me.
2. `bin/new-job feature <slug> --project <name|path>` (add `--base <ref>` only if I named a starting point).
3. Write the request in `job.md`, verbatim, and its `intake` Log row. If the project is the factory itself, ask me to approve that route first, as **Opening a job** says.
4. `bin/start-foreman <job-id>`.
5. Show `bin/jobs`.
