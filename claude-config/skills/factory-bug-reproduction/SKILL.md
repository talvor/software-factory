---
name: factory-bug-reproduction
description: For factory agents. How to build a tight, red-capable feedback loop for a reported bug, minimise it, raise the reproduction rate of a non-deterministic bug, rank falsifiable hypotheses and redact secrets, stopping before any fix. Loaded at startup by agents whose definition lists it.
---

# Reproducing a bug

Your job ends when a loop goes red for the reported bug and you have ranked what might cause it. You never change product code. Whoever fixes the bug takes over from your output.

When exploring the codebase, read `GLOSSARY.md` (if it exists) for the vocabulary of the modules involved, and check ADRs in the area you touch.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `diagnosing-bugs`, from the `mattpocock-skills` plugin (Matt Pocock). It is split into this skill and `factory-bug-fixing`.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the redaction rule, building a feedback loop, the completion criterion, reproduce and minimise, non-deterministic bugs and ranked hypotheses. Dropped instrumentation, the fix and cleanup phases (they moved to `factory-bug-fixing`), the human-in-the-loop script and the live checkpoint with the developer, because agents here never talk to the developer. Added where throwaway harnesses may live and that the loop must go red for the reported bug and no other.

## Redact

You show commands, outputs and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place. Build loops against environment variables, so the credential stays in the environment rather than in what you show. Captured artifacts carry auth headers: quote only the lines that carry the signal.

If the redacted output is not enough to reproduce the bug, say so in your report and mark it **blocking**.

## Build a feedback loop

**This is the skill.** If you have a **tight** pass/fail signal for the bug, one that goes red on _this_ bug, the cause can be found. If you do not, no amount of staring at code will help. Spend disproportionate effort here.

### Ways to build one, in roughly this order

1. **Failing test** at whatever seam reaches the bug: unit, integration, end to end.
2. **HTTP request script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing the output against a known-good snapshot.
4. **Headless browser script** that drives the UI and asserts on the page, console or network.
5. **Replay a captured trace.** Save a real request, payload or event log to disk and replay it through the code path in isolation.
6. **Throwaway harness.** A minimal subset of the system (one service, mocked dependencies) that exercises the bug's code path with one call.
7. **Property or fuzz loop.** For "sometimes wrong output", run many random inputs and look for the failure.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat".
9. **Differential loop.** Run the same input through the old and new version (or two configs) and diff the outputs.

The deliverable is a failing test, so end with option 1 wherever a seam allows. Use the others to find the bug, then turn what you learn into the test.

### Where throwaway harnesses go

Your write limit allows test files only, and you create files only with the Write and Edit tools. A script harness (options 2 to 9) must therefore be written as a test-named file in the project's test folder, or be a command that needs no new file, with any output sent to a temporary directory. Delete it before you finish, unless it is the failing test you are delivering. Leave no other new file in the worktree.

### Tighten the loop

Once you have _a_ loop, tighten it:

- Faster: cache fixtures, skip unrelated initialisation, narrow the test scope.
- Sharper: assert on the specific symptom, not "did not crash".
- More deterministic: pin time, seed random numbers, isolate the filesystem, freeze the network.

A 30-second flaky loop is barely better than none. A 2-second deterministic one is tight.

### Non-deterministic bugs

The goal is a **higher reproduction rate**, not a clean repro. Loop the trigger 100 times, run in parallel, add stress, narrow timing windows, inject sleeps. A bug that fails 50% of the time is debuggable; one at 1% is not, so keep raising the rate. Record the rate you reached.

### When you cannot build a loop

Stop and say so. List what you tried. Say what you need: access to an environment that reproduces it, a redacted captured artifact (log dump, trace, core dump), or permission for temporary instrumentation. Mark it **blocking**. Do **not** guess a cause without a loop, and do not write a test you have not seen fail.

### Completion criterion

The loop is done when you can name **one command** (a test invocation or a script) that you have **already run at least once** (show the invocation and its redacted output), and that is:

- [ ] **Red-capable**: it drives the real bug code path and asserts the reported symptom, so it goes red on this bug and green once fixed. "Runs without erroring" does not count.
- [ ] **Red for this bug and no other**: it fails on the assertion that states the symptom, not on an error in preparing the test, a missing fixture or a different bug nearby. Wrong bug means wrong fix.
- [ ] **Deterministic**: the same verdict every run (non-deterministic bugs: a pinned, high reproduction rate).
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: it runs unattended.

Reading code to find the seam is fine. If you catch yourself committing to a theory of the cause before this command exists, stop: jumping to a hypothesis is the failure this skill prevents.

## Reproduce and minimise

Run the loop and watch it go red. Confirm:

- [ ] It produces the failure the **report** describes, not one nearby.
- [ ] It reproduces across multiple runs.
- [ ] You captured the exact symptom (error message, wrong output, timing), so the fixer can check the fix addresses it.

Then shrink it to the **smallest scenario that still goes red**. Cut inputs, callers, configuration, data and steps one at a time, re-running after each cut, and keep only what is load-bearing. Done when removing any remaining element makes the loop go green. A minimal repro leaves fewer things to suspect and makes the clean regression test.

If you forced the red by changing a test fixture or input (never product code) to prove the test can fail, `diff` against a pristine copy to prove the mutation landed, and undo it before you finish.

## Hypothesise

Write **3 to 5 ranked hypotheses** before anyone tests one, because a single hypothesis anchors on the first plausible idea. Make each **falsifiable** by stating its prediction:

> If <X> is the cause, then <changing Y> will make the bug disappear, or <changing Z> will make it worse.

A hypothesis with no prediction is a guess: sharpen it or drop it. Put the ranked list in your report, marked as suspected, with the code path (`file:line`) behind each. Do not test them by changing product code: that is the fixer's job.

## Done

You are done when the report holds the red command and its output, the minimised scenario, the reproduction rate for non-deterministic bugs, and the ranked hypotheses, and the worktree holds only the failing test.
