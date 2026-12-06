---
name: factory-spec-questions
description: For factory agents. How a spec writer words its open questions in the grilling format (numbered, each with a recommended answer, worded so "yes" accepts it) and raises glossary term conflicts as questions. Loaded at startup by agents whose definition lists it.
---

# Open questions in the grilling format

A spec's open questions are the decisions the developer still has to make. Write them so the developer can accept your recommendations with a plain "yes". This skill changes how you word the questions, not the spec's structure.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `grilling`, from the `mattpocock-skills` plugin (Matt Pocock). Only its question format and its rules on facts versus decisions are taken.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the numbered question format, the recommended answer and the "yes accepts it" wording. Dropped the interview loop and the rounds: a spec writer cannot wait for answers, so it lists every open question once and the orchestrator takes them to the developer. Added the blocking marker and the glossary conflict rule.

## Format

Number every question (**Q1**, **Q2**, ...) and mark it `BLOCKING` or `NON-BLOCKING`. A question is blocking when work cannot sensibly start without its answer. Give each a recommended answer.

```
❓ **Q1** - **<question title>** (BLOCKING): <question body, with any choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer: ask "Should invites expire after 7 days?", not "How long should invites last?".

## Facts and decisions

Finding facts is your job, never the developer's. If the answer is in the project's code, docs or glossary, look it up and write it in the spec. Ask only decisions, such as scope, behaviour and priorities.

## Glossary conflicts

If the project has a `GLOSSARY.md`, use its terms in the spec and avoid the synonyms it lists under _Avoid_. When the request uses a word that conflicts with the glossary (a synonym it avoids, or a term used with a different meaning), do not silently pick one. Raise it as a question, in the format above, naming both terms and recommending the glossary's term.
