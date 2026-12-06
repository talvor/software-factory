---
name: factory-code-review
description: For factory agents. How a reviewer reviews one axis of a diff, Standards or Spec, and reports it on its own, with a fixed list of design smells as judgement calls that the project's documented standards override. Loaded at startup by agents whose definition lists it.
---

# Reviewing one axis

A change is reviewed along two axes, each by a separate reviewer call so that neither masks the other:

- **Standards:** does the code follow this project's documented coding standards?
- **Spec:** does the code do what the originating spec asked for?

A change can pass one axis and fail the other. Code that follows every standard but builds the wrong thing passes Standards and fails Spec. Code that does what the spec asked but breaks the project's conventions passes Spec and fails Standards.

Your brief names **one** axis. Review only that axis. Never merge the two, never rerank across them and never start another agent: the orchestrator makes the two calls and presents the reports side by side.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `code-review`, from the `mattpocock-skills` plugin (Matt Pocock).
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the two axes, the fixed list of design smells with its two binding rules, the per-axis briefs and the reason for keeping the axes apart. Dropped pinning the fixed point, finding the spec and the standards sources, starting one sub-agent per axis and aggregating their reports, because the orchestrator now does those steps and no reviewer starts another agent. Dropped the pointer to the source's configuration command. Reports use the factory's finding format and severities.

## Before you start

Your brief gives you the diff command and the spec path (Spec axis) or the list of standards sources (Standards axis). If the diff is empty or does not resolve, stop and say so. If the Spec axis has no spec, report "no spec available" and stop.

Skip anything tooling already enforces (formatter, linter, typechecker). Report only what you can point to in the diff.

## Standards axis

Read every standards source in your brief, and the project's `CLAUDE.md`. Report:

1. **Violations of documented standards:** cite the standard (file and the rule). These can be `blocking` or `should-fix`.
2. **Design smells from the list below:** name the smell and quote the hunk. These are **always judgement calls**, marked `should-fix` or `nit`, never `blocking`.

Two rules bind the smell list:

- **The project overrides.** A documented project standard always wins. Where it endorses something the list would flag, suppress the smell.
- **Always a judgement call.** Write "possible Feature Envy", not "Feature Envy". The list applies even when the project documents no standards.

The smells, each as *what it is* → *how to fix*:

- **Mysterious Name:** a function, variable or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design is murky.
- **Duplicated Code:** the same logic shape appears in more than one hunk or file in the change. → extract the shared shape and call it from both.
- **Feature Envy:** a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps:** the same few fields or parameters keep travelling together. → bundle them into one type and pass that.
- **Primitive Obsession:** a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches:** the same `switch` or `if` cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery:** one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change:** one file or module is edited for several unrelated reasons. → split it so each module changes for one reason.
- **Speculative Generality:** abstraction, parameters or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains:** long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man:** a class or function that mostly just delegates onward. → cut it and call the real target directly.
- **Refused Bequest:** a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance and use composition.

## Spec axis

Read the spec named in your brief, then the diff. Report:

1. **Missing or partial:** requirements and acceptance criteria the spec asked for that the diff does not meet, or meets in part.
2. **Not asked for:** behaviour in the diff that the spec did not ask for (scope creep).
3. **Implemented wrongly:** requirements that look implemented but where the code looks wrong.

Quote the spec line for each finding. Include correctness defects you find while checking a criterion (logic errors, unhandled errors, empty states). Say which acceptance criteria are met, so a clean report is visible as clean.

## Report

Use the finding format from your definition and severities `blocking`, `should-fix` and `nit`. Keep it under 400 words. Open with the axis name (`Standards` or `Spec`), end with the verdict your definition gives, and do not comment on the other axis.
