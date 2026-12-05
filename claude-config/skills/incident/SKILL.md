---
name: incident
description: Investigate a production incident from logs and error reports and produce a timeline and suspected cause; optionally hand off to a bug job.
disable-model-invocation: true
argument-hint: "<what's broken, when it started, pasted errors/logs> [repo=<path>]"
---

Run an **incident job** as the orchestrator.

Report: $ARGUMENTS

Default target repo (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps:
1. Set up the job: create `jobs/<YYYYMMDD>-incident-<slug>/job.md` from the template (type: incident), then survey the stack into `stack.md`.
2. incident-investigator → save `incident.md`.
3. Present the summary, impact, timeline, suspected cause with confidence, and the suggested mitigation.
4. Offer to start `/fix-bug` from the proposed bug description. Don't start it until I say so.
