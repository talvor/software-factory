---
name: feature
description: Run the feature pipeline (spec → design → plan → build and tests → review → docs) for a request or ticket.
disable-model-invocation: true
argument-hint: "<request or ticket text> [repo=<path>]"
---

Run a **feature job** as the orchestrator.

Request: $ARGUMENTS

Default target repo (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps (see the orchestrator's Pipelines section for the details):
1. Set up the job: create `jobs/<YYYYMMDD>-<slug>/job.md` from `jobs/_template/job.md` (type: feature), survey the stack into `stack.md`, and create branch `factory/<job-id>` in the target repo from a clean default branch.
2. spec-writer → save `spec.md`. **Stop and ask me** about any BLOCKING open questions.
3. architect → `design.md`. If the work touches APIs or the database, also run api-designer → `api.md`.
4. task-planner → save `plan.md`.
5. implementer and test-writer in parallel (implementer does any schema tasks first). test-writer gets the spec only.
6. Run the test suite to confirm the state.
7. code-reviewer and security-reviewer in parallel, plus performance-reviewer if the change touches queries, data loading or heavy client code. Save each review.
8. Send blocking findings back for fixing. Allow at most 2 rounds, then escalate to me.
9. docs-maintainer → `docs.md`.
10. Update `metrics/agent-scorecard.csv`, set the job status to `awaiting-human-merge`, and give me a summary: what changed, test results, review verdicts, open items, and the branch to review. Don't merge or push.
