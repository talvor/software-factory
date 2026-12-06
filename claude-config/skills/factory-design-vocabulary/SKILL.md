---
name: factory-design-vocabulary
description: For factory agents. The shared design vocabulary (module, interface, depth, seam, leverage, locality, deletion test) that designs and reviews use, so they speak the same language. Loaded at startup by agents whose definition lists it.
---

# Design vocabulary

Design **deep modules**: a lot of behaviour behind a small interface, placed at a clean seam, testable through that interface. Use these terms exactly: don't substitute "component", "service", "API" or "boundary". Consistent language is the whole point.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `codebase-design`, from the `mattpocock-skills` plugin (Matt Pocock).
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the glossary, the deep-versus-shallow guidance, the principles, the testability rules and the relationships. Dropped the "Going deeper" links, the deepening reference and the parallel design exploration, which starts other agents and which only the orchestrator may do.

## Glossary

**Module**: anything with an interface and an implementation. Scale-agnostic: a function, class, package, or a slice that spans tiers. _Avoid_: unit, component, service.

**Interface**: everything a caller must know to use the module correctly: the type signature, but also invariants, ordering constraints, error modes, required configuration and performance characteristics. _Avoid_: API, signature (too narrow, they refer only to the type-level surface).

**Implementation**: what's inside a module, its body of code. Distinct from **adapter**: a thing can be a small adapter with a large implementation (a database repository) or a large adapter with a small implementation (an in-memory fake). Say "adapter" when the seam is the topic, "implementation" otherwise.

**Depth**: leverage at the interface. The amount of behaviour a caller (or test) can exercise per unit of interface they have to learn. A module is **deep** when a large amount of behaviour sits behind a small interface, **shallow** when the interface is nearly as complex as the implementation.

**Seam** (Michael Feathers): a place where you can alter behaviour without editing in that place; the *location* at which a module's interface lives. Where to put the seam is its own design decision, distinct from what goes behind it. _Avoid_: boundary (overloaded with DDD's bounded context).

**Adapter**: a concrete thing that satisfies an interface at a seam. Describes *role* (what slot it fills), not substance (what's inside).

**Leverage**: what callers get from depth. More capability per unit of interface they learn. One implementation pays back across N call sites and M tests.

**Locality**: what maintainers get from depth. Change, bugs, knowledge and verification concentrate in one place rather than spreading across callers. Fix once, fixed everywhere.

## Deep versus shallow

**Deep module** = small interface + lots of implementation.

```
┌─────────────────────┐
│   Small interface   │  ← few methods, simple params
├─────────────────────┤
│                     │
│  Deep implementation│  ← complex logic hidden
│                     │
└─────────────────────┘
```

**Shallow module** = large interface + little implementation (avoid).

```
┌─────────────────────────────────┐
│       Large interface           │  ← many methods, complex params
├─────────────────────────────────┤
│  Thin implementation            │  ← just passes through
└─────────────────────────────────┘
```

When designing an interface, ask:

- Can I reduce the number of methods?
- Can I simplify the parameters?
- Can I hide more complexity inside?

## Principles

- **Depth is a property of the interface, not the implementation.** A deep module can be built from small, swappable parts; they just aren't part of the interface. A module can have **internal seams** (private to its implementation, used by its own tests) as well as the **external seam** at its interface.
- **The deletion test.** Imagine deleting the module. If complexity vanishes, it was a pass-through. If complexity reappears across N callers, it was earning its keep.
- **The interface is the test surface.** Callers and tests cross the same seam. If you want to test *past* the interface, the module is probably the wrong shape.
- **One adapter means a hypothetical seam. Two adapters means a real one.** Don't introduce a seam unless something actually varies across it.

## Designing for testability

1. **Accept dependencies, don't create them.** `processOrder(order, paymentGateway)` is testable; `processOrder(order)` that builds its own gateway inside is not.
2. **Return results, don't produce side effects.** `calculateDiscount(cart): Discount` is testable; `applyDiscount(cart): void` that mutates the cart is harder.
3. **Small surface area.** Fewer methods mean fewer tests. Fewer params mean simpler test arrangement.

## Relationships

- A module has exactly one interface (the surface it presents to callers and tests).
- Depth is a property of a module, measured against its interface.
- A seam is where a module's interface lives.
- An adapter sits at a seam and satisfies the interface.
- Depth produces leverage for callers and locality for maintainers.

## Rejected framings

- **Depth as a ratio of implementation lines to interface lines** (Ousterhout): rewards padding the implementation. Use depth as leverage instead.
- **"Interface" as the TypeScript `interface` keyword or a class's public methods**: too narrow. Here it includes every fact a caller must know.
- **"Boundary"**: overloaded with DDD's bounded context. Say seam or interface.
