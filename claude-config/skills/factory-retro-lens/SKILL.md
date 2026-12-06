---
name: factory-retro-lens
description: For factory agents. The retro lens for observing a job's process and fixing it: five categories for each observation, and the rule that a mechanical failure gets a proposal for a deterministic check while prose rules are kept for judgement calls. Loaded at startup by agents whose definition lists it.
---

# The retro lens

Look at a job the way a retrospective looks at a coding session: ask what in the agent's **environment** would have prevented the failure, not only what the agent did wrong. This skill changes how observations are sorted and what is proposed for them. It does not change the observation format beyond adding a category.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `retro`, from the `mattpocock-skills` plugin (Matt Pocock). Its categories and its mechanical-versus-judgement rule are taken.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept five categories (navigation, automated checks, standards, tool economy, information access). Dropped the steps that read session logs and present candidates to the user, the steering-file and no-op categories, and the other skill it loads. Mapped the coding-standards rule onto the factory: the deterministic check is a `bin/` script or hook, and the prose rules are the agents' instructions.

## Categories

Give each observation exactly one category:

- **navigation**: an agent was slow or wrong finding the right file, or missed a dependency between files. The fix is a pointer to the right place.
- **automated checks**: a mistake that a script could have caught, or a check that exists but is not wired in or is silently broken. Read the existing checks first (`bin/factory-check`, `bin/test`, hooks), so an unwired check is the finding, not a new one.
- **standards**: an agent, usually a reviewer, broke or missed a rule, or a rule is unclear, redundant or missing.
- **tool economy**: an expensive or repeated tool call that a cheaper command or a script would have replaced.
- **information access**: a needed fact was not available to the agent, such as a log, a result or a file outside its tools.

## Mechanical failures and judgement calls

For an observation in **standards** (and any other that is a repeat of the same slip), decide first which kind it is:

- **Mechanical:** a fixed pattern a script can detect: a banned command, a missing or misplaced file, a count over a limit, a field left out of an output. Suggest a **deterministic check** (a new test or rule in the factory's own checking scripts, or a hook) and say what it would test. Do not suggest another prose rule. A prose rule that a check could enforce is the wrong fix.
- **Judgement call:** something no script could decide, such as whether a spec is clear or a review is fair. Keep it as a prose rule in the agent's instructions: reword or remove first, add last.

A check is a script or hook, which the improver cannot write. When the fix is a check, the proposal describes it for the developer to build. It is never a workaround in prose.
