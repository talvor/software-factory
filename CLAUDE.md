# Software Factory: house rules

This folder is a software factory. The **orchestrator** (the main agent, started with `bin/factory`) takes a job, runs the matching pipeline, and hands each stage to a specialist subagent in `.claude/agents/`. Every agent here inherits these rules. If a rule here conflicts with the target repo's own `CLAUDE.md`, follow the target repo, except for the guardrails below, which always apply.

## Jobs

- Every job works on exactly one **target repo**, which must be a **registered project** (`bin/project list`). Only a human registers or removes projects.
- Jobs are opened only with `bin/new-job`, which creates the job folder and a new git worktree at `worktrees/<project>/<job-id>/`.
- All work on a job happens in its **worktree**. Wherever agent instructions or briefs say "target repo" or `<repo>`, they mean the worktree. Never change files or switch branches in the registered project's own checkout.
- Create and edit files only with the Write and Edit tools, never through the shell (heredocs, redirection, in-place editing commands or one-off scripts). Files changed by git, the factory's `bin/` commands and the repo's own tooling (such as install, format, generate, build and test) are fine, as is scratch output in a temporary directory. If a write is refused, stop and report it as blocking. No brief overrides this.
- Each job has a folder `jobs/<job-id>/` in this factory. `<job-id>` is `YYYYMMDD-<short-slug>`, for example `20261205-invite-teammates`.
- Agents with write tools write their full output to the file in the job folder that the brief names, then return a **short summary** of no more than 15 lines: what they did, the file path, and any blockers.
- Read-only agents (planners and reviewers) have no write tools. They return their full output in the reply under the heading their prompt gives, and the orchestrator saves it to the job folder.
- Code changes go on the branch `factory/<job-id>`, checked out in the job's worktree. Never commit to `main`/`master`.

## Questions and reviews for the developer

- Anything the developer must answer or review is presented with **Lavish** (`bin/lavish`, see the `human-review` skill).
- Only the orchestrator talks to the developer. Other agents report their questions and documents back to it, marking questions that block progress as **blocking**.
- Never use `lavish-axi share` or otherwise publish job pages.

## Self-assessment

- Every job is checked (`bin/factory-check`), graded by the **evaluator** and reviewed by the **observer**. Nobody grades their own work, and no one argues with or edits a grade.
- The factory's instructions change only through an improvement job (`/improve`): the **improver** proposes edits in a worktree of the factory, and a **human** applies them with `bin/improve apply`. Improvement jobs have no target project.
- Instructions stay generic. Nothing from a project (names, paths, code, data) goes into them.

## Before touching a target repo

The factory makes **no assumptions about a project's stack**. Languages, frameworks, databases, test tools, hosting and conventions are inferred from the target repo itself, never from defaults.

1. Read the job's `stack.md` (written by the orchestrator at the start of each job), then the target repo's `CLAUDE.md`, `AGENTS.md` and `README.md` if present.
2. Use the real commands for install, lint, typecheck, test and build that `stack.md` records, or that you find in the repo's manifests, scripts, Makefile or CI config. Don't guess them. If you can't find a command, say so.
3. Follow the repo's existing patterns (folder layout, naming, error handling, data access, migrations, commit messages) before you introduce anything new. Apply security and performance checks in the terms of the repo's actual stack.

## Guardrails (always apply)

- **Humans approve** merges, migrations on production data and deploys. Agents propose and humans decide. No agent pushes, merges, deploys, or runs migrations against anything but a local database. Never edit a migration that has already been applied.
- **Reviewers are read-only.** An agent that reviews never fixes. It reports findings, and someone else fixes them.
- **Tests are the referee.** Don't weaken, skip or delete a test to make a change pass. If a test looks wrong, say so in your output and stop.
- **Secrets:** never read, print or commit secret files (such as `.env` files), keys or tokens. Use example or template config files to learn variable names.
- **Small changes.** Make the smallest change that meets the brief. Don't make drive-by refactors.
- **Stay in scope.** If the brief is unclear or the work needs something outside your tools, stop and say what you need. Don't improvise around it.

## Output style

Plain, specific and short. Give file paths with line numbers. Mark findings `blocking`, `should-fix` or `nit`.

## Agent skills

### Issue tracker

Issues and specs for this repo live in GitHub Issues (`talvor/software-factory`, public). Agents don't file or change issues unless the human asks. See `docs/agents/issue-tracker.md`.

### Triage labels

Default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. See `docs/agents/domain.md`.
