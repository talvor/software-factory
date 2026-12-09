---
name: feature
description: Run the feature pipeline (spec → design → plan → build and tests → review → docs) for a request.
disable-model-invocation: true
argument-hint: "<request text> [project=<name|path>]"
---

Run a **feature job** as the orchestrator.

Request: $ARGUMENTS

Default project (from bin/factory): !`echo "${FACTORY_PROJECT:-<none set>}"`

Steps (see the orchestrator's Pipelines section for the details):
1. Set up the job: open the job with `bin/new-job feature <slug> --project <name|path>` (refuse if the project isn't registered), then survey the stack of the new worktree into `stack.md` and install dependencies there.
2. spec-writer → save `spec.md`. **Stop and ask me** about any BLOCKING open questions.
3. architect → `design.md`. If the work touches APIs or the database, also run api-designer → `api.md`.
4. task-planner → save `plan.md`.
5. implementer and test-writer in parallel (implementer does any schema tasks first). test-writer gets the spec only: the orchestrator's Pipelines, Feature step 4 says what its brief may carry and when it runs after implementer instead.
6. Run the test suite, and any checks the plan lists for after the build, to confirm the state. If any fail, send product defects back to implementer; a wrong test goes to test-writer, which fixes it against the spec and never weakens it to pass. Then run them again. These rounds count towards the limit in step 8; after that, escalate to me.
7. In parallel: code-reviewer for the Standards axis (`review-code-standards.md`), code-reviewer for the Spec axis (`review-code-spec.md`), security-reviewer, plus performance-reviewer if the change touches queries, data loading or heavy client code. Save each review in its own file. Never merge the two code reviews.
8. Send blocking findings back for fixing. Allow at most 2 rounds, then escalate to me.
9. docs-maintainer → `docs.md`.
10. Set the job status to `awaiting-human-merge`, save `summary.md` (`factory-merge-summary` skill: summary as a diagram or tree, before and after evidence, merge danger), push `factory/<job-id>` and open a PR with `summary.md` as its body (the orchestrator's "Push and PR"), and show it on the gate page with: the PR URL (or "no PR: <reason>"), what changed, test results, review verdicts (the Standards and Spec reviews under separate headings, side by side, not merged), open items, and the branch to review. Don't merge.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Assessment** steps.
