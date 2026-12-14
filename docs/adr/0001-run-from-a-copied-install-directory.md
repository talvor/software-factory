---
status: proposed
---

# The factory runs from a copied install directory, and its state lives only there

The factory used to run from its own repository, with `projects.tsv`, `jobs/`, `worktrees/` and `metrics/` beside the code. It now runs from `$XDG_DATA_HOME/ai-factory` (fallback `~/.local/share/ai-factory`), a copy of the code made by `bin/install` from the source repository. Reinstalls replace the code and keep the state. Scripts find their root from their own location, so there is no root environment variable, and `bin/improve` finds the source repository through a `source` file that `bin/install` writes.

## Considered Options

- Symlink `bin/` and `.claude/` to the source repository: rejected, because switching a branch in the source would change running agents, which defeats the separation.
- Keep running in the source repository and point state elsewhere with an environment variable: rejected, because every launch would have to forward it and a missing variable would silently use the wrong state.

## Consequences

Edits to the factory take effect only after `bin/install`, so `/improve apply` re-runs it. State is not in git history and is not migrated: old jobs and worktrees stay in the source repository. `bin/factory-check` and `bin/improve` need the `source` file, because the install is not a git repository.
