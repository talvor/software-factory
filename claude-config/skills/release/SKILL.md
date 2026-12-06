---
name: release
description: Prepare a release (changelog, release notes, version and migration-order check, security review of the release diff) and stop for the developer's approval before deploy.
disable-model-invocation: true
argument-hint: "[target ref, default HEAD of default branch] [project=<name|path>]"
---

Run a **release job** as the orchestrator.

Target: $ARGUMENTS

Default project (from bin/factory): !`echo "${FACTORY_PROJECT:-<none set>}"`

Steps:
1. Set up the job: open the job with `bin/new-job release <slug> --project <name|path>` (refuse if the project isn't registered), then survey the stack of the new worktree into `stack.md`. Use a slug like `release-<version-or-date>`, with hyphens instead of dots. Add `--base <ref>` if the target below names one. The worktree is detached, with no branch.
2. release-manager → save `release.md`.
3. security-reviewer on the release diff (last release tag → target) → save `review-security.md`.
4. Set the status to `awaiting-human-approval` and present: the version recommendation, release notes, migration order and deploy sequence with risks, the security verdict, and the pre-deploy checklist.
5. **Stop.** The developer approves and deploys. Don't tag, push, run remote migrations or deploy.

Before the final report or gate, and also if the job escalates or fails, run the orchestrator's **Assessment** steps.
