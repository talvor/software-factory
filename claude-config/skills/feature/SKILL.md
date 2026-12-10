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
10. Save `summary.md` (the orchestrator's Pipelines, Feature step 9 names the summary skill). It is the PR body.
11. pr-shepherd → `ci.md`, following the orchestrator's **PR and CI** section: it pushes `factory/<job-id>`, opens the PR and watches its CI checks, and its first line is the verdict (`CI: GREEN`, `CI: NO CI`, `CI: PENDING`, `CI: ESCALATED` or `NO PR: <reason>`). If it added commits, re-review only those (Standards, Spec and security reviews, saved separately). Blocking findings go back for fixing within the same limit of 2 rounds as steps 6 and 8, then escalate to me.
12. Set the job status to `awaiting-human-merge` and show the gate page with: the PR URL (or "no PR: <reason>"), the CI verdict and final CI check results (`CI: NO CI` and `CI: PENDING` are not green), any commits pr-shepherd added, what changed, test results, review verdicts (the Standards and Spec reviews under separate headings, side by side, not merged, and the same for the re-review), open items, and the branch to review. Don't merge.

**A feature job on the factory itself** (the project is the factory repo, used only for changes to non-instruction files, such as `bin/` scripts and hooks, which `/improve` may not make; instruction changes go only through `/improve`): add a Decisions entry citing the decision page where I approved that route, and run every step above with its owning agent, skipping none. If a stage's agent was added mid-session (for example by `bin/install`), stop and ask me to restart the session rather than doing that stage yourself. Say on the gate page that I run `bin/install` after the merge.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Assessment** steps.
