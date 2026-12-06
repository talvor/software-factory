---
name: factory-task-slicing
description: For factory agents. How a planner slices work into vertical tracer-bullet tasks that each can be verified alone, with blocking edges, prefactoring first, and expand then contract for wide mechanical changes. Loaded at startup by agents whose definition lists it.
---

# Slicing work into tasks

A plan is a list of **tasks**. Each task is a tracer bullet: a narrow but complete path through the code that can be verified on its own. Write the plan in the format the task-planner's definition gives. This skill changes how you choose the tasks, not the format.

Use the project's `GLOSSARY.md` terms in task names if it exists, and respect any ADRs in the area you touch.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `to-tickets`, from the `mattpocock-skills` plugin (Matt Pocock). Only its slicing and blocking-edge guidance is taken.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the vertical-slice rules, prefactoring, blocking edges and expand–contract. Dropped the tracker, triage-label and ticket-publishing steps and the step of quizzing the user: here the planner returns a plan and the orchestrator takes it to the developer. Mapped "blocking edges" onto the plan's `Depends on` field and "verifiable on its own" onto `Done when`.

## Vertical slices

- Each task cuts a narrow but **complete** path through every layer it touches (schema, API, UI, tests). It is not a horizontal slice of one layer, such as "all the models" or "all the endpoints".
- A finished task is demoable or verifiable on its own. Its `Done when` is a check someone can run or observe for that task alone, not "the feature works" and not a check that waits on a later task.
- Each task fits in a single fresh context window, and is small enough to review on its own.
- Prefactor first. Look for changes that make the real work easier ("make the change easy, then make the easy change") and plan them as the earliest tasks.

## Blocking edges

Under `Depends on`, list the tasks that **block** this one: those that must finish before it can start. List only genuine blockers, not every earlier task. A task with no blockers says `none` and can start at once. Check that the edges form no cycle, so some task can always start.

## Wide mechanical changes: expand, migrate, contract

A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** reaches most of the codebase, so a single edit breaks many call sites at once and no vertical slice could land green. Do not force it into one task. Plan it as three steps:

1. **Expand.** One task adds the new form beside the old one, so nothing breaks.
2. **Migrate in batches.** Move callers to the new form in tasks sized by blast radius (per package or directory). Each batch task depends on the expand task. The old form still exists, so the suite stays green between batches.
3. **Contract.** One task deletes the old form once no caller is left. It depends on every migrate batch.

If the batches cannot stay green alone, keep the same sequence but say in the plan that the batches share an integration branch and that the final task integrates and verifies; green is promised only there.
