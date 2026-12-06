---
name: factory-merge-summary
description: For factory agents. The template for the merge-gate summary of a feature or bug job: a diagram or tree of what changed, before and after evidence, and a merge-danger rating (one-way or two-way door, blast radius). Loaded when the orchestrator writes a job's summary file.
---

# The merge-gate summary

At a merge gate the developer decides whether to merge. Give them a summary they can judge in a minute: what changed, proof that it works, and how bad it is if it is wrong. Save it as `summary.md` in the job folder and show it on the gate's decision page.

Use this template:

```markdown
## Summary

<diagram, diff-sketch, or tree>

## Evidence

- **Before:** <output / failing test run / screenshot>
  **After:** <output / passing test run / screenshot>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>
```

Skip all preambles and keep prose brief. Use the project's domain language from `GLOSSARY.md` if it has one.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `pr`, from the `mattpocock-skills` plugin (Matt Pocock). The menu of visuals in Summary comes from a skill by Dex Horthy (Humanlayer), as credited in the plugin.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the three-section template and the guidance for each section. Dropped the full-code-block option and the code examples, replacing them with prose so the skill fits any stack. Aimed it at the job's `summary.md` and the gate page instead of a pull request body. Added where the evidence comes from.

## Summary

Pick the smallest view that makes the key point clear. Keep only the calls, files, states and boundaries that answer what the developer needs to decide. Use one view, or a few if they each add something; don't overwhelm.

- **Logic or an algorithm:** pseudocode.
- **Runtime control flow:** a call tree.
- **UI structure:** a component tree, with the state and module boundaries that matter.
- **File responsibility or a broad refactor:** a shallow file tree.
- **Interaction, control flow or data flow:** a Mermaid diagram.
- **What changes, where the surrounding shape already exists:** a `diff` block in the shape of the topic (a tree, a call tree, a file tree or pseudocode), with `+` and `-` lines.

Place each visual next to the short text it supports.

## Evidence

Concrete proof that the change works, as a before and after.

- Screenshots are best, when the change is visual and the environment can take them.
- Execution output is next: test results and console output. For a bug job, the reproducer's failing test before the fix and the same test passing after. For a feature job, a spec acceptance criterion's test that had no behaviour to pass before and passes now. Show the exact test, in pseudocode.
- Take the evidence from the job's own files (`repro.md`, `validation.md`, the recorded test runs), never from memory. If there is no before, say so and why.

## Merge Danger

- **Door.** A *two-way door* can be walked back: a revert undoes it. A *one-way door* cannot: destructive actions, data or schema changes already applied, published interfaces others depend on, and other hard-to-reverse decisions. A change that is cheap to roll back is lower risk.
- **Blast radius.** The scope of the impact if the change is wrong, in one word, for example "none", "one module", "all callers" or "all users". Add the ramifications a reader would not guess: breakage for consumers, behaviour changes for existing data, layout shifts.
