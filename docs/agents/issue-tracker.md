# Issue tracker: GitHub Issues (the repo lives on Bitbucket)

The repo and its pull requests live on Bitbucket Cloud (`talvor/software-factory`, private); `origin` points there. Bitbucket Cloud has no issue tracker, so issues and specs live as GitHub issues on the earlier GitHub repo `talvor/software-factory`. Use the `gh` CLI for all issue operations.

**Factory agents don't create, comment on, label or close issues unless the human asks.** The GitHub repo is public, so anything published in its issues is public.

## Conventions

`gh` can't infer the GitHub repo from `git remote -v` any more, because `origin` is on Bitbucket. Name it on every command below with `-R talvor/software-factory` (or set `GH_REPO=talvor/software-factory` for the session), and use `repos/talvor/software-factory/...` in `gh api` paths.

- **Create an issue**: `gh issue create -R talvor/software-factory --title "..." --body "..."`. Use a heredoc for multi-line bodies.
- **Read an issue**: `gh issue view <number> -R talvor/software-factory --json number,title,body,labels,comments`.
- **List issues**: `gh issue list -R talvor/software-factory --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'` with appropriate `--label` and `--state` filters.
- **Make an issue a sub-issue of a parent**: `gh issue create -R talvor/software-factory --parent <parent> ...`, or `gh issue edit <parent> -R talvor/software-factory --add-sub-issue <child>` afterwards (`gh` 2.94+). Older `gh`: `gh api --method POST repos/talvor/software-factory/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>` (database id, as in **Blocking** below). Without sub-issues, put `Part of #<parent>` at the top of the child body.
- **Comment on an issue**: `gh issue comment <number> -R talvor/software-factory --body "..."`
- **Apply / remove labels**: `gh issue edit <number> -R talvor/software-factory --add-label "..."` / `--remove-label "..."`
- **Close**: `gh issue close <number> -R talvor/software-factory --comment "..."`

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

Pull requests are on Bitbucket (`https://bitbucket.org/talvor/software-factory/pull-requests`), which `gh pr` does not reach, and no factory command lists, comments on or declines them there; setting this flag to `yes` needs such a command first. Bitbucket pull requests have no labels, so the triage labels apply only to issues.

Issue numbers (GitHub) and pull request numbers (Bitbucket) are separate number spaces, and GitHub also holds the pull requests from before the move to Bitbucket, numbered with its issues. So a bare `#42` may be a GitHub issue, an older GitHub pull request or a Bitbucket pull request. Go by the text around it; where that doesn't decide, check `gh issue view 42 -R talvor/software-factory`, `gh pr view 42 -R talvor/software-factory` and Bitbucket pull request 42, and ask the developer if more than one exists.

## When a skill says "publish to the issue tracker"

Create a GitHub issue on `talvor/software-factory`, as in **Create an issue** above.

## When a skill says "fetch the relevant ticket"

Read it as in **Read an issue** above.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body. `gh issue create -R talvor/software-factory --label wayfinder:map`.
- **Child ticket**: an issue linked to the map as a GitHub sub-issue (see **Make an issue a sub-issue of a parent**). Where sub-issues aren't enabled, add the child to a task list in the map body and put `Part of #<map>` at the top of the child body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: GitHub's **native issue dependencies**, the canonical, UI-visible representation. Add an edge with `gh api --method POST repos/talvor/software-factory/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where `<blocker-db-id>` is the blocker's numeric **database id** (`gh api repos/talvor/software-factory/issues/<n> --jq .id`, _not_ the `#number` or `node_id`). GitHub reports `issue_dependencies_summary.blocked_by` (open blockers only, the live gate). Where dependencies aren't available, fall back to a `Blocked by: #<n>, #<n>` line at the top of the child body. A ticket is unblocked when every blocker is closed.
- **Frontier query**: list the map's open children (`gh issue list -R talvor/software-factory --state open`, scoped to the map's sub-issues / task list), drop any with an open blocker (`issue_dependencies_summary.blocked_by > 0`, or an open issue in the `Blocked by` line) or an assignee; first in map order wins.
- **Claim**: `gh issue edit <n> -R talvor/software-factory --add-assignee @me`, the session's first write.
- **Resolve**: `gh issue comment <n> -R talvor/software-factory --body "<answer>"`, then `gh issue close <n> -R talvor/software-factory`, then append a context pointer (gist + link) to the map's Decisions-so-far.
