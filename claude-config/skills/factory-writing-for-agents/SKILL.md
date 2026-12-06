---
name: factory-writing-for-agents
description: For factory agents. How to write instructions that agents follow predictably (context pointers, progressive disclosure, completion criteria, avoiding sprawl). Loaded at startup by agents whose definition lists it.
---

# Writing instructions for agents

Use this when you edit any document an agent reads: an agent definition, a skill, a project or factory `CLAUDE.md`. An agent takes the same process every run, so the writing decides how reliably it takes the right one. Make the smallest edit that fixes the observed cause.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `writing-for-agents`, from the `mattpocock-skills` plugin (Matt Pocock).
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept context pointers, progressive disclosure, completion criteria, sprawl, leading words, negation and pruning. Dropped the human-cost discussion, the splitting rules and the skill frontmatter mechanics, because the improver may not change frontmatter or skills' packaging. Condensed the rest to a checklist.

## Context pointers

A **context pointer** is a line that names material outside the agent's context and says when to reach it. A skill's description and a line in a `CLAUDE.md` naming a doc are both pointers. The wording of the pointer decides when the agent reaches the material.

- State what the material is, then the distinct cases that should trigger it.
- Put the leading word first.
- One trigger per case: synonyms for one case are one case written twice.
- If a must-have target sits behind a weak pointer, sharpen the wording before you inline the material.

## Progressive disclosure

Rank material by how soon the agent needs it:

1. **Steps**: what the agent does, in order, in the main file.
2. **Reference**: rules and facts consulted on demand, in the main file.
3. **Disclosed reference**: a separate file behind a pointer, loaded only when the pointer fires.

Keep in the main file what every case needs, and move behind a pointer what only some cases reach. Reference that should be disclosed, left among the steps, buries them. Keep a concept's definition, rules and caveats together under one heading.

## Completion criteria

End every step on a condition that tells the agent it is done. A vague bound ("understanding reached") invites stopping early, so sharpen it until done and not-done can be told apart. The strongest criteria are checkable and exhaustive ("every modified module accounted for", not "produce a change list").

## Avoid sprawl

A document that is too long thins the agent's attention, even when every line is true. Before you add a line:

- Find the one place the meaning already lives and edit it there. A meaning kept in two places drifts, and inflates its weight.
- Leave out what the environment already answers (scripts, config, `--help` output). Keep what the agent cannot find by looking: the unwritten convention, the reason for a choice.
- Remove a line that no longer bears on the task or that the agent already obeys by default, and delete the whole sentence.
- Prefer rewording or removing a rule to adding one.

## Wording

- State the behaviour you want. Steering by prohibition brings the forbidden behaviour into context. Keep a prohibition only for a hard guardrail, and pair it with what to do instead.
- Use one existing, well-known word for a repeated idea ("tight loop", "red") in place of a sentence that circles it, and repeat that word exactly.
