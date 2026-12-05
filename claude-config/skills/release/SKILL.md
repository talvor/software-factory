---
name: release
description: Prepare a release (changelog, release notes, version and migration-order check, security review of the release diff) and stop for human approval before deploy.
disable-model-invocation: true
argument-hint: "[target ref, default HEAD of default branch] [repo=<path>]"
---

Run a **release job** as the orchestrator.

Target: $ARGUMENTS

Default target repo (from bin/factory): !`echo "${FACTORY_TARGET_REPO:-<none set>}"`

Steps:
1. Set up the job: create `jobs/<YYYYMMDD>-release-<version-or-date>/job.md` from the template (type: release), then survey the stack into `stack.md`. Don't create a branch.
2. release-manager → save `release.md`.
3. security-reviewer on the release diff (last release tag → target) → save `review-security.md`.
4. Set the status to `awaiting-human-approval` and present: the version recommendation, release notes, migration order and deploy sequence with risks, the security verdict, and the pre-deploy checklist.
5. **Stop.** A human approves and deploys. Don't tag, push, run remote migrations or deploy.
