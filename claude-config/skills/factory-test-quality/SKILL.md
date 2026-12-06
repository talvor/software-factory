---
name: factory-test-quality
description: For factory agents. What makes a test worth keeping: test behaviour through public interfaces, only at the seams the spec names, and avoid implementation-coupled and tautological tests. Loaded at startup by agents whose definition lists it.
---

# Writing tests worth keeping

Tests verify behaviour through public interfaces, not implementation details. Code can change entirely and the tests should not. A good test reads like a specification: "user can check out with a valid cart" says what capability exists, and it survives refactors because it ignores internal structure.

Read the project's `GLOSSARY.md` if it exists, so test names use the project's domain language.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `tdd`, from the `mattpocock-skills` plugin (Matt Pocock). Only its test-quality part is taken.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept what a good test is, seams, the anti-patterns (implementation-coupled, tautological) and the mocking guidance. Dropped the test-first cycle and its rules, the "slice" guidance that belongs to it, and the step of confirming seams with the user: here the spec names the seams, and the test-writer works from the spec alone. Replaced the code examples with prose so the skill fits any stack.

## Seams: where tests go

A **seam** is the public boundary you test at: the place where you observe behaviour without reaching inside. Tests live at seams, never against internals.

**Test only at the seams the spec names** in its Testing Decisions section. You cannot test everything, so the spec's seams are how effort lands on the critical paths and the complex logic.

- Before writing any test, list the seams the spec names. Every test you write maps to one of them.
- If the spec names no seam, or the behaviour of a criterion cannot be seen at any seam it names, do not choose one yourself. Report it as a **blocking** question for the orchestrator and test what you can at the seams you do have.
- Do not read the implementation to find a seam. A seam is a public boundary the spec describes.

## Anti-patterns

- **Implementation-coupled.** The test mocks internal collaborators, calls private methods, asserts on call counts or call order, or checks the result through a side channel (such as querying the database directly instead of using the public interface). The tell: the test breaks when you refactor and behaviour has not changed.
- **Tautological.** The assertion recomputes the expected value the way the code does, so the test passes by construction and can never disagree with the code. Examples: asserting that a sum equals a sum of the same inputs computed in the test, a snapshot written by running the code, a constant compared with itself. Take expected values from an independent source of truth: a known literal, a worked example, or the spec.

## What a good test looks like

- It describes behaviour a caller cares about (WHAT, not HOW), and its name says so.
- It uses the public interface only, so it survives internal refactors.
- It makes one logical assertion.
- It checks an effect through the interface that caused it: after creating a user, retrieve the user through the public lookup, don't read the table.
- Its expected value is a literal or a worked example, not a recomputation.

## Mocking

Mock only at **system boundaries**:

- external services (payment, email and the like)
- time and randomness
- the database or file system, only when a real test instance is not practical (prefer the real one)

Never mock your own modules or internal collaborators, or anything else you control.

At a boundary, pass the dependency in rather than creating it inside, so a test can substitute it. Prefer one specific operation per external call over one generic fetcher with conditional logic: each substitute then returns one shape, test preparation needs no branching, and it is clear which operation a test exercises.
