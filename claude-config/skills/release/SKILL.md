---
name: release
description: Open a release job and start its foreman, which prepares the release (changelog, release notes, version and migration-order check, security review of the release diff) and stops for the developer's approval before deploy.
disable-model-invocation: true
argument-hint: "[target ref, default HEAD of default branch] project=<name|path>"
---

Open a **release job** as the dispatcher. You don't run its pipeline: its foreman does, as the foreman's **Pipelines**, Release, says, and stops at the gate. I approve and deploy.

Target: $ARGUMENTS

Steps (the dispatcher's **Opening a job**):
1. Find the project named and check it with `bin/project resolve <name|path>`. If it isn't registered, refuse the job and tell me to register it with `bin/project add <path>`. If no project is named, ask me.
2. `bin/new-job release <slug> --project <name|path>`. Use a slug like `release-<version-or-date>`, with hyphens instead of dots. Add `--base <ref>` if the target names one. The worktree is detached, with no branch.
3. Write the target in `job.md` as the request, and its `intake` Log row.
4. `bin/start-foreman <job-id>`.
5. Show `bin/jobs`.
