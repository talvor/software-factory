---
name: feature
description: Run the feature pipeline (spec → design → plan → build and tests → review → docs) for a request or ticket.
disable-model-invocation: true
argument-hint: "<request or ticket text> [project=<name|path>]"
---

Run a **feature job** as the orchestrator.

Request: $ARGUMENTS

Default project (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps (see the orchestrator's Pipelines section for the details):
1. Set up the job: open the job with `bin/new-job feature <slug> --project <name|path>` (refuse if the project isn't registered), then survey the stack of the new worktree into `stack.md` and install dependencies there.
2. spec-writer → save `spec.md`. **Stop and ask me** about any BLOCKING open questions.
3. architect → `design.md`. If the work touches APIs or the database, also run api-designer → `api.md`.
4. task-planner → save `plan.md`.
5. implementer and test-writer in parallel (implementer does any schema tasks first). test-writer gets the spec only: from the plan, its brief takes just the test filenames reserved for it.
6. Run the test suite, and any checks the plan lists for after the build, to confirm the state. If any fail, send product defects back to implementer; a wrong test goes to test-writer, which fixes it against the spec and never weakens it to pass. Then run them again. These rounds count towards the limit in step 8; after that, escalate to me.
7. code-reviewer and security-reviewer in parallel, plus performance-reviewer if the change touches queries, data loading or heavy client code. Save each review.
8. Send blocking findings back for fixing. Allow at most 2 rounds, then escalate to me.
9. docs-maintainer → `docs.md`.
10. Update `metrics/agent-scorecard.csv`, set the job status to `awaiting-human-merge`, and give me a summary: what changed, test results, review verdicts, open items, and the branch to review. Don't merge or push.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Self-assessment** steps.
