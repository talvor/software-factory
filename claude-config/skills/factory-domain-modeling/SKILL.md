---
name: factory-domain-modeling
description: For factory agents. The bar for recording an architecture decision record (ADR), plus the glossary and ADR formats, so the architect writes an ADR only for a decision that earns one. Loaded at startup by agents whose definition lists it.
---

# Recording decisions and terms

Record a decision only when it earns a record. Most design decisions are easy to reverse, and an ADR for them is noise that later readers must wade through.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `domain-modeling`, from the `mattpocock-skills` plugin (Matt Pocock).
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the three-part bar for an ADR, what qualifies, the ADR format and numbering, and the glossary format. Dropped the live-session habits (challenging the developer's terms, inventing scenarios, updating the glossary inline), because agents here never talk to the developer. Changed "offer an ADR" to "write an ADR", and added the project's own format as the first choice.

## The bar for an ADR

Write an ADR only when **all three** are true:

1. **Hard to reverse:** the cost of changing your mind later is meaningful.
2. **Surprising without context:** a future reader will look at the code and wonder "why on earth did they do it this way?"
3. **The result of a real trade-off:** there were genuine alternatives and you picked one for specific reasons.

If any one is missing, write no ADR. If a decision is easy to reverse, it will just be reversed. If it is not surprising, nobody will wonder why. If there was no real alternative, there is nothing to record beyond "we did the obvious thing". The reasoning still belongs in `design.md` under **Alternatives considered**; it just does not become an ADR.

A design made only of reversible decisions writes **no ADR**. Say so in `design.md` ("No ADR: every decision here is easy to reverse") instead of writing a thin one.

### What qualifies

- **Architectural shape.** "We're using a monorepo." "The write model is event-sourced, the read model is projected into Postgres."
- **Integration patterns between contexts.** "Ordering and Billing communicate via domain events, not synchronous HTTP."
- **Technology choices that carry lock-in.** Database, message bus, auth provider, deployment target. Not every library: just the ones that would take a quarter to swap out.
- **Boundary and scope decisions.** "Customer data is owned by the Customer context; other contexts reference it by ID only." The explicit no-s are as valuable as the yes-s.
- **Deliberate deviations from the obvious path.** "We're using manual SQL instead of an ORM because X." Anything where a reasonable reader would assume the opposite. These stop the next engineer from "fixing" something that was deliberate.
- **Constraints not visible in the code.** "We can't use AWS because of compliance requirements." "Response times must be under 200ms because of the partner API contract."
- **Rejected alternatives when the rejection is non-obvious.** If you considered GraphQL and picked REST for subtle reasons, record it; otherwise someone will suggest GraphQL again in six months.

## ADR format

Follow the project's existing ADR format first. If it has none, use this one.

ADRs live in `docs/adr/` and use sequential numbering: `0001-slug.md`, `0002-slug.md`. Scan `docs/adr/` for the highest number and add one. Create the directory only when the first ADR is needed. If the project has a `GLOSSARY-MAP.md`, a decision that belongs to one context goes in that context's own `docs/adr/`, and a system-wide one in the root `docs/adr/`.

```md
# {Short title of the decision}

{1-3 sentences: what's the context, what did we decide, and why.}
```

An ADR can be a single paragraph. The value is in recording *that* a decision was made and *why*, not in filling out sections. Add these only when they carry real value:

- **Status** frontmatter (`proposed | accepted | deprecated | superseded by ADR-NNNN`): useful when decisions are revisited. A new ADR from the architect is `proposed`, because the developer approves it.
- **Considered Options**: only when the rejected alternatives are worth remembering.
- **Consequences**: only when non-obvious downstream effects need to be called out.

If your design contradicts an existing ADR, say so in `design.md` rather than silently overriding it.

## Glossary format

Use the project's `GLOSSARY.md` for vocabulary. Change it only when the design resolves a term the project really needs, and only the terms specific to this project's context. A glossary holds no implementation details: it is not a spec or a scratch pad.

```md
# {Context Name}

{One or two sentence description of what this context is and why it exists.}

## Language

**Order**:
{A one or two sentence description of the term}
_Avoid_: Purchase, transaction
```

- **Be opinionated.** When several words exist for one concept, pick the best and list the others under `_Avoid_`.
- **Keep definitions tight.** One or two sentences. Define what it IS, not what it does.
- **Only project-specific terms.** General programming concepts (timeouts, error types, utility patterns) do not belong.
- **Group terms under subheadings** when clusters emerge.
- A repo with a `GLOSSARY-MAP.md` has several contexts: the map lists where each `GLOSSARY.md` lives and how the contexts relate. With only a root `GLOSSARY.md` it is one context.
