---
name: factory-bug-fixing
description: For factory agents. How to test a bug's ranked hypotheses with tagged debug output, fix the confirmed cause, remove every tag before finishing, and state the confirmed hypothesis in the commit message. Loaded at startup by agents whose definition lists it.
---

# Fixing a bug

Start from a failing test and a ranked list of hypotheses that someone else produced. You do not rebuild the reproduction and you never edit tests. If the failing test does not go red for the reported bug, or goes red for a different one, stop and say so: that is the reproducer's job, not yours.

## Provenance

- **Vendored skill.** An adapted copy of a third-party skill, kept in the factory so it changes only when the developer changes it.
- **Source skill:** `diagnosing-bugs`, from the `mattpocock-skills` plugin (Matt Pocock). It is split into this skill and `factory-bug-reproduction`.
- **Plugin version:** 1.3.1
- **Commit:** `49dd158`
- **Licence:** MIT, Copyright (c) 2026 Matt Pocock. Permission is granted, free of charge, to use, copy, modify and distribute this software and its documentation, provided that this copyright notice and the MIT permission notice are kept with all copies or substantial portions. The software is provided "as is", without warranty of any kind.
- **Changes made:** renamed and given a description that says it is for factory agents. Kept the instrumentation rules (one variable at a time, debugger before logs, tagged output, the performance branch), the fix step and the cleanup checklist with the correct hypothesis stated in the commit message. Dropped building the feedback loop, minimising and hypothesis ranking (they moved to `factory-bug-reproduction`) and writing the regression test, because the reproducer already wrote it and the fixer may not edit tests. Added where throwaway harnesses may live.

## Redact

You show commands, outputs and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place, and quote only the lines that carry the signal.

## Test the hypotheses

Run the failing test and confirm it fails for the reported bug. Then take the ranked hypotheses in order. Each probe must map to one hypothesis's prediction, and you **change one variable at a time**.

Tool preference:

1. **Debugger or REPL inspection**, if the environment supports it. One breakpoint beats ten log lines.
2. **Targeted debug output** at the boundaries that tell the hypotheses apart.
3. Never "log everything and grep".

**Tag every line of debug output** with a unique prefix, for example `[DEBUG-a4f2]`, using one tag for the whole job. Cleanup becomes a single search: tagged output dies, untagged output survives.

**Performance regressions.** Logs are usually wrong. Take a baseline measurement first (timing harness, profiler, query plan), then bisect. Measure first, fix second.

### Where throwaway harnesses go

Your write limit excludes test files. Keep any throwaway script out of the project's test folders: run it from a command with output in a temporary directory, or put it in the worktree under a clearly marked name that does not look like a test file (the write limit blocks those names) and delete it before you finish. Stage only the fix files when you commit, never the harness. Never add or change a test to make a probe easier.

## Fix

Fix the **confirmed cause**, not the symptom, and make the smallest change that does it. Do not special-case the failing test's input. Look for the same pattern elsewhere and **report** it, but do not fix it unless the brief says so.

Remove your debug output before running the final checks, then:

1. Run the failing test: it must pass now.
2. Run the rest of the suite, lint and typecheck with the project's real commands.
3. Re-run the reproducer's original command if it was not a test.

If you cannot confirm any hypothesis, stop and report what you probed and what each probe showed. Do not guess a fix.

## Cleanup

Required before you finish:

- [ ] The failing test passes, and no test file changed.
- [ ] **All tagged debug output is gone.** Search the worktree for your tag (`git grep` the prefix, and check untracked files too) and confirm there are no matches. Show the search and its empty result.
- [ ] No throwaway harness, scratch file or temporary change is left. `git status` shows only the fix.
- [ ] **The commit message states the confirmed hypothesis**: what the cause was, in a sentence or two, and how you confirmed it. Say which hypothesis from the ranked list it was, or that it was a new one. Follow the project's commit message convention otherwise.

## Done

You are done when the fix is committed with the confirmed hypothesis in the message, the cleanup search comes back empty, and your report lists the root cause, the change, the results before and after, and any similar patterns you saw.
