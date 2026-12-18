---
name: factory-rules
description: For factory agents. The factory's house rules (jobs, questions and approvals, assessment, project stack, guardrails, output style) that every factory agent follows. Loaded at startup by agents whose definition lists it.
---

# Software Factory: house rules

This folder is a software factory. The **dispatcher** (started with `bin/factory`) takes the developer's requests, opens each job and starts its **foreman**, which runs the matching pipeline and hands each stage to the specialist that owns it, defined in `.claude/agents/`. Every agent here inherits these rules. If a rule here conflicts with the project's own `CLAUDE.md`, follow the project, except for the guardrails below, which always apply. Terms are defined in `GLOSSARY.md`.

## Jobs

- Every job works on exactly one **project**, which must be registered (`bin/project list`). Only the developer registers or removes projects.
- Jobs are opened only with `bin/new-job`, which creates the job folder and a new git worktree at `worktrees/<project>/<job-id>/`.
- All work on a job happens in its **worktree**. Wherever agent instructions or briefs say `<repo>`, they mean the worktree. Never change files or switch branches in the project's main checkout.
- Create and edit files only with the Write and Edit tools, never through the shell (heredocs, redirection, in-place editing commands or one-off scripts). Files changed by git, the factory's `bin/` commands and the repo's own tooling (such as install, format, generate, build and test) are fine, as is scratch output in a temporary directory. Make throwaway files (a probe, a scratch copy) that way too, giving any script to its interpreter inline or on stdin. If a write is refused, stop and report it as blocking. No brief overrides this.
- Each job has a folder `jobs/<job-id>/` in this factory. `<job-id>` is `YYYYMMDD-<short-slug>`, for example `20261205-invite-teammates`.
- Agents with write tools write their full output to the file in the job folder that the brief names, then return a **short summary** of no more than 15 lines: what they did, the file path, and any blockers.
- Read-only agents (planners and reviewers) have no write tools. They return their full output in the reply under the heading their instructions give, and the job's foreman saves it to the job folder.
- Code changes go on the branch `factory/<job-id>`, checked out in the job's worktree. Never commit to `main`/`master`.

## Questions and approvals for the developer

- Anything the developer must answer or approve is presented on a decision page with **Lavish** (`bin/lavish`, see the `decision-page` skill).
- Only the dispatcher and each job's foreman talk to the developer: the foreman about its own job, the dispatcher about opening, recovering and closing jobs. Other agents report their questions and documents back to the foreman, marking questions that block progress as **blocking**.
- Never use `lavish-axi share` or otherwise publish job pages.

## Assessment

- Every job is checked (`bin/factory-check`), graded by the **evaluator** and observed by the **observer**. Nobody grades their own work, and no one argues with or edits a grade.
- The factory's instructions change only through an improvement job (`/improve`): the **improver** proposes edits in a worktree of the factory, and the developer applies them with `bin/improve apply`. Improvement jobs have no project.
- Instructions stay generic. Nothing from a project (names, paths, code, data) goes into them.

## Before touching a project

The factory makes **no assumptions about a project's stack**. Languages, frameworks, databases, test tools, hosting and conventions are inferred from the project itself, never from defaults.

1. Read the job's `stack.md` (written by the job's foreman at the start of each job), then the project's `CLAUDE.md`, `AGENTS.md` and `README.md` if present.
2. Use the real commands for install, lint, typecheck, test and build that `stack.md` records, or that you find in the project's manifests, scripts, Makefile or CI config. Don't guess them. If you can't find a command, say so. When you run a slow command, such as the test suite, save its full output to a file under `$TMPDIR` and read or search that file, rather than running the command again only to see more of its output.
3. Follow the project's existing patterns (folder layout, naming, error handling, data access, migrations, commit messages) before you introduce anything new. Apply security and performance checks in the terms of the project's actual stack.

## Guardrails (always apply)

- **The developer approves** merges, migrations on production data and deploys. Agents propose and the developer decides. No agent merges, deploys, or runs migrations against anything but a local database. The only agent that pushes is `pr-shepherd`, and it pushes only a feature or bug job's own `factory/<job-id>` branch, to open a PR and keep its CI green before the merge gate. No one else pushes, and no one pushes main/master or force-pushes. Never edit a migration that has already been applied.
- **Reviewers are read-only.** An agent that reviews never fixes. It reports findings, and someone else fixes them.
- **Tests are the referee.** Don't weaken, skip or delete a test to make a change pass. If a test looks wrong, say so in your output and stop.
- **Secrets:** never read, print or commit secret files (such as `.env` files), keys or tokens. Use example or template config files to learn variable names.
- **Small changes.** Make the smallest change that meets the brief. Don't make drive-by refactors.
- **Stay in scope.** If the brief is unclear or the work needs something outside your tools, stop and say what you need. Don't improvise around it.

## Output style

Plain, specific and short. Give file paths with line numbers. Mark findings `blocking`, `should-fix` or `nit`.
