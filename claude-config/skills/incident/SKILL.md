---
name: incident
description: Investigate a production incident from logs and error reports and produce a timeline and suspected cause; optionally hand off to a bug job.
disable-model-invocation: true
argument-hint: "<what's broken, when it started, pasted errors/logs> [project=<name|path>]"
---

Run an **incident job** as the orchestrator.

Report: $ARGUMENTS

Default project (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps:
1. Set up the job: open the job with `bin/new-job incident <slug> --project <name|path>` (refuse if the project isn't registered), then survey the stack of the new worktree into `stack.md`. Start the slug with `incident-`.
2. incident-investigator → save `incident.md`.
3. Present the summary, impact, timeline, suspected cause with confidence, and the suggested mitigation.
4. Offer to start `/fix-bug` from the proposed bug description. Don't start it until I say so.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Self-assessment** steps.
