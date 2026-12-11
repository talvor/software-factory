---
name: incident
description: Open an incident job and start its foreman, which investigates logs and error reports, produces a timeline and suspected cause, and may offer a bug job.
disable-model-invocation: true
argument-hint: "<what's broken, when it started, pasted errors/logs> project=<name|path>"
---

Open an **incident job** as the dispatcher. You don't run its pipeline: its foreman does, as the foreman's **Pipelines**, Incident, says. If I agree on its gate page to a bug job, the foreman writes `follow-up.md` and you open that job at the handover.

Report: $ARGUMENTS

Steps (the dispatcher's **Opening a job**):
1. Find the project named and check it with `bin/project resolve <name|path>`. If it isn't registered, refuse the job and tell me to register it with `bin/project add <path>`. If no project is named, ask me.
2. `bin/new-job incident <slug> --project <name|path>`. Start the slug with `incident-`.
3. Write the report in `job.md`, verbatim, and its `intake` Log row.
4. `bin/start-foreman <job-id>`.
5. Show `bin/jobs`.
