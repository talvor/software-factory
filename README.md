# Software Factory

A Claude Code setup in which you talk to one **dispatcher** agent, which opens each job and starts a **foreman** for it. Each foreman runs its job's pipeline in its own session and hands every stage to the specialist that owns it. It's built from the *Domain Agents for a Software Factory* doc. The terms used here are defined in [GLOSSARY.md](GLOSSARY.md).

## Quick start

Run `bin/install` from the main checkout of the source repository (not from a linked worktree). It copies the factory's code into the install directory, `$XDG_DATA_HOME/ai-factory`, or `~/.local/share/ai-factory` when `XDG_DATA_HOME` is unset or empty (a relative `XDG_DATA_HOME` is refused). Then launch and register by full path. `bin/install` changes no PATH or shell profile.

```bash
cd ~/Development/software-factory                    # the source repository
bash bin/install                                     # builds the install directory and prints its path
~/.local/share/ai-factory/bin/project add ~/path/to/your-web-app   # register the project (name defaults to the folder name)
~/.local/share/ai-factory/bin/factory                # opens the dispatcher in the tmux session `factory`
```

**Seeding.** The first install copies the source repository's `projects.tsv` into the install directory if it has one. Later installs never touch the install's `projects.tsv`. Old jobs, worktrees and metrics stay in the source repository and are not read by the installed factory.

**Reinstalling.** Run `bin/install` again after any change to `bin/`, `claude-config/`, `CLAUDE.md`, `GLOSSARY.md` or `jobs/_template/`. It replaces the code and keeps all state (`projects.tsv`, `jobs/`, `worktrees/`, `metrics/`). Running dispatcher and foreman sessions need a restart to pick up the new code. A second install running at once is refused. A reinstall replaces `.claude/` whole, so any file you added or edited by hand in the install directory's `.claude/` is lost: make changes in `claude-config/` in the source repository.

**Improving the factory.** `/improve` works on the source repository, whose path is recorded in the install's `source` file. `bin/improve apply <id>` merges the proposal there, then runs `bin/install` from the source repository so the install picks it up.

Plain `claude` sessions in the source repository no longer find `.claude/settings.json`: it exists only in the install directory.

Then, to the dispatcher, naming the project in each request:

```
/feature Let workspace owners invite teammates by email project=your-web-app
/fix-bug Invite link returns 404 after the invitee signs up. Expected: lands on /workspace project=your-web-app
/release project=your-web-app
/incident 500s on the billing endpoint since 14:10 project=your-web-app. Pasted error and logs below...
/improve
```

`bin/factory` takes no arguments. It creates the tmux session `factory` if it is missing, with window 0 named `dispatcher` running `claude --agent dispatcher` with the factory's settings (`.claude/factory-settings.json`) and house rules (the `factory-rules` skill), and attaches to it (or switches to it inside tmux). Run it again at any time: it never starts a second dispatcher. It records the dispatcher's session in `jobs/_dispatcher/session`; a dispatcher started any other way refuses every tool call. The tmux status line shows `bin/jobs --summary`, refreshed every 30 seconds. To start the dispatcher afresh, type `/exit` in its window and run `bin/factory`; it catches up on anything that finished meanwhile. Running plain `claude` in the install directory starts an ordinary session: no default agent, no factory hooks and no house rules, only the permission ask and deny lists in `.claude/settings.json`.

## Projects and worktrees

Jobs run only against registered projects. The registry is `projects.tsv`, which is local to your machine and not committed.

```bash
bin/project add <path-to-repo> [name]   # run from the install directory (or by its full path)
bin/project list
bin/project remove <name>
bin/project exclusive <name> [on|off]   # off by default
```

**Jobs at once.** At most 3 foremen may be unfinished at once (one setting: `LIMIT` in `bin/slots`). A foreman counts until it finishes, so jobs awaiting your merge don't count, and a crashed foreman keeps its slot until you resume, restart or stop it. Over the limit, the dispatcher still opens a job and marks it `queued` (`bin/jobs` lists it under running, marked "queued"); it starts the oldest queued job when a slot frees. Mark a project `exclusive` when its jobs can't share a fixed port or a local database: it then has at most one running foreman, and a second job on it queues. The stack survey notes in `stack.md` when a project looks like it needs this. There is no warning when two jobs are open on one project; conflicts surface at merge. `bin/improve apply` lists the running foremen and asks you to confirm, and `bin/jobs` marks a running job whose factory version differs from the installed one.

The dispatcher opens every job with `bin/new-job` (an improvement with `bin/improve start`), which refuses unregistered projects and creates a new worktree at `worktrees/<project>/<job-id>/`. Feature and bug jobs get the branch `factory/<job-id>`; release and incident jobs get a detached worktree. Both start from the local default branch (nothing is fetched), so the project's main checkout is never switched and its uncommitted changes are not included.

Every job is run by its own **foreman**, which the dispatcher starts with `bin/start-foreman <job-id>` in a window of the tmux session `factory` (switch to it to watch it or type into it). The window is titled `<job-id> [<stage>]` with the stage the foreman is running, `<job-id> [finished]` once it finishes, or just `<job-id>` before a stage is set. tmux works the title out on each status refresh, so it can be up to about 30 seconds behind. It is shown in your window-list theme as it was when the window opened: a theme change reaches an open foreman window when it is next started or recovered, and a window opened before this feature keeps the bare job id until it is restarted. Ask the dispatcher for the index, or run `bin/jobs` yourself: open jobs grouped as waiting on you (with the page to open), awaiting your merge, needs attention (escalated, or a foreman that is dead or stalled) and running (shown with the stage the foreman is running), oldest first. A dead or stalled foreman is never recovered automatically: the dispatcher asks you whether to continue, resume (`bin/start-foreman <job-id> --resume`), restart (`--restart`, a fresh session that continues after the last logged stage) or stop it. You get a desktop notification when a foreman waits on a decision page or a permission prompt. Tell the dispatcher when you've merged a job, and it records it.

A new worktree has no untracked files, so dependencies are installed per job, and any local config or secret files the project needs must be added by you.

Worktrees stay until you remove them. To clear closed jobs (status merged, applied, done, discarded or abandoned), ask the dispatcher to clean up: it runs `bin/cleanup` (a dry run that deletes nothing) and shows you a decision page, and only after your approval runs `bin/cleanup --yes <approved job ids>` (with `--force <job-id>` for forced ones; a bare `--yes` is refused). That removes each job's worktree, branch, foreman window and job folder. It keeps `metrics/`, `projects.tsv`, the projects' main checkouts and open jobs. A job with uncommitted changes or unmerged commits is kept unless you tick it for `--force <job-id>`, which destroys that work; a job whose foreman window is still live is never removed. To remove one by hand:

```bash
git -C <path-to-repo> worktree remove <factory>/worktrees/<project>/<job-id>
```

To remove only the worktree and branch of one merged job, and keep its job folder for a later `bin/cleanup`, run `bin/remove-worktree <job-id>`. It acts only on a feature or bug job whose status (first word) is `merged`, and refuses any other status or job type, or a job record whose Project isn't a usable name. It removes the worktree with `git worktree remove`, never forced (a worktree directory you deleted by hand only loses its entry in git's list), then deletes the `factory/<job-id>` branch with `git branch -D`, since a squash-merged branch doesn't look merged to git, and skips a part that is already gone. It prints one line per part (`removed`, `already gone`, `kept` or `failed`) and a result line. It closes no window, contacts no remote, and never changes the job folder, `metrics/`, `projects.tsv` or the project's main checkout. Ignored files in the worktree (installed dependencies, local config) are deleted with it. It removes nothing and keeps the job, with the first reason found, when:

- `can't read tmux windows`: tmux's window list can't be read for any reason other than no server or no session `factory` (tmux not runnable, a timeout, or an error such as a sandbox refusal), followed by the detail (tmux's first error line, `tmux exited <n> with no message`, or `timed out after 10 s`); it refuses to guess whether a foreman is still live, so run it again where tmux can be reached;
- `foreman window still live`: a window of the tmux session `factory` named exactly by the job id has a live process;
- `project not registered or checkout missing`;
- `worktree not known to the project's git`: a directory at the worktree path that git doesn't list as that worktree;
- `can't read worktree status`;
- `uncommitted changes`: tracked changes or untracked files;
- `commits on no branch (detached HEAD)`: the worktree's detached HEAD is on no branch;
- `branch checked out in another worktree`, such as the main checkout;
- `unpushed commits`: the branch has commits that are not on its pushed PR branch, read from the local `origin/factory/<job-id>` (nothing is fetched). With no pushed branch the `merged` status is trusted, since a squash merge hides whether the branch was merged.

No option forces removal; forcing a kept job is done through `bin/cleanup`. Exit status 0 means removed, nothing left to remove, or kept on purpose; 1 means git's worktree list couldn't be read (only the result line is printed) or a removal step failed (fix the cause and run it again); 2 means a usage error or a refusal. Once the worktree is gone, the job's Status must be exactly `merged` and its Log needs a `cleanup` row, or `bin/factory-check` reports the missing worktree as FAIL instead of INFO.

## Questions and approvals (Lavish)

When the factory needs an answer from you, or a document approved, the job's foreman (or, before a job exists, the dispatcher) builds a decision page (HTML) and opens it in your browser with [Lavish Editor](https://github.com/kunchenguid/lavish-axi). You answer or annotate there, and the agent that asked picks up your feedback. Pages are saved in `jobs/<id>/review/` (the dispatcher's in `jobs/_intake/`).

All calls go through `bin/lavish`, which needs Node (`npx`), pins the `lavish-axi` version (override with `LAVISH_AXI_VERSION`), turns its telemetry off, and refuses `share`, which would publish a page to a third-party host.

Markdown documents are shown as formatted HTML: `bin/render-md <page.html>` fills each `<!-- md ../spec.md -->` … `<!-- /md -->` block in a page, using a pinned `markdown-it` through `npx`. Raw HTML in a document is not passed through.

## Assessment

The factory grades its own work and proposes fixes to its own instructions. You decide whether they apply.

| Step | Who | What it does | Output |
|---|---|---|---|
| Record | hooks → `bin/observe-event` | logs tool failures, blocked writes, pushes and messages, auto-mode denials and finished specialists | `metrics/events.jsonl` |
| Check | `bin/factory-check <job>` | mechanical checks: missing stages and outputs, `stack.md` written after a specialist ran, a missing CI record, a PR title in `ci.md` that is missing, over 65 characters, holds a URL or is the job's Request (`WARN pr-title`), a feature plan whose test-writer task names a path path-guard's tests mode would refuse (`FAIL test-writer-files`, judged by path-guard itself; `bin/factory-check --plan <job>` runs only this check), a finished feature or bug job whose Request names an issue but whose `summary.md` has no `Closes #<n>` line, an unknown status, wrong branch, deleted or skipped tests, secret files; the worktree-removal answer (`removal-answer`: FAIL when a feature or bug job's Decisions by the developer have no `Remove the worktree and branch after you merge? → Yes` or `→ No` once its merge gate is answered, WARN when the last answer is Yes, the job is merged and its worktree is still there although its last `cleanup` row has neither `kept:` nor `per developer`; skipped before the gate is answered and for jobs whose factory version doesn't ask the question); a refused write retried within 10 s (`guard-retry` WARN: the same agent refused on the same target again within 10 s of the last refusal); a line in `observations.md` that `bin/assess open-suggestions` would drop or misread (`FAIL observations`, one per problem `bin/assess check-observations` reports, for any job type and status; a missing or empty file gives none); a finished feature or bug job whose `stack.md` Known environment failures name test or check steps while `ci.md`'s first line is not exactly `CI: GREEN` or there is no `ci.md` (`WARN known-failures`, naming those steps: left to CI, they may have run nowhere); an `INFO self-job` line when the job's project path is the factory itself | `jobs/<id>/checks.txt` |
| Check skills | `bin/skill-check` | checks the installed skills: each skill an agent lists exists and at most two load, no agent can call arbitrary skills, and each vendored skill carries its source, commit and licence, is described as for factory agents and has no name clash with the plugin | printed `FAIL` lines |
| Grade | evaluator | grades every agent's output 1–5, with evidence | `evaluation.md`, `metrics/evaluations.csv` |
| Observe | observer | finds process failures and patterns across jobs, and the instruction that allowed them; marks a suggestion that needs a hook or check you build with a `developer-built: hook` or `developer-built: check` field | `observations.md` |
| Rewrite | improver (`/improve`) | edits instructions in `worktrees/.factory/<id>/` on branch `improve/<id>` | `proposal.md` |
| Apply | **you** | `bin/improve apply <id>` in your terminal: checks, shows the diff, merges, sets the job's Status to `applied`, reinstalls (`bin/improve discard <id>` drops the proposal and sets `discarded`) | merge commit |

`bin/assess report` shows average grades per agent and factory version, so you can see whether a change helped. `bin/assess report --version <v>` shows, per agent, the jobs and average grade before and after factory version `<v>` (an agent with no jobs on one side shows `none`). Versions are ordered by the earliest date a grade was recorded for them, at day resolution, so the command fails if `<v>` shares that date with another version, leaves out grades whose version is `unknown`, and can be thrown off when re-grading an old job moves that version's date later. To undo one: `git revert -m 1 <merge-commit>` in the source repository, then `bash bin/install` there.

`bin/assess open-suggestions` lists the observer suggestions marked `developer-built` that are not closed yet, one row per job and observation. When you have built or dropped one, `bin/assess close-suggestion <job-id> <observation-id> "<reason>"` closes it: the date and reason go to `metrics/suggestion-closures.csv`, and a closed item can't be closed again. `bin/assess check-observations <job-id>` checks one job's `observations.md` for what open-suggestions would drop or misread: a header-like line that is not an observation header, a `developer-built` line with an empty value or a value other than `hook`, `check` or `script`, and an observation with more than one `developer-built` line. It prints one FAIL line per problem with its line number, then a count line, and exits 1 if there is any problem. With no job id it checks every job folder, of any job type. It writes nothing.

What the improver can't change (`bin/improve check` rejects it): scripts, hooks, settings, any frontmatter (so no new tools, permissions or skills for an agent), every vendored skill, the evaluator, observer and improver definitions, and the guardrail, developer-question, assessment and hard-rule sections. It also rejects instructions that name a registered project.

Assessment data is local and not committed. Each assessment costs two extra agent runs per job.

To check the factory itself, run `bin/test` from the source repository or a worktree of it. It finds its tests itself: every file directly in `bin/` whose name ends in `-test` or `-test.py` runs as its own test step, in name order, with python3 or bash as its first line says, so a new test needs no edit to `bin/test`. It also runs from the install directory, where term-check, config-check and any test that has a line starting `# bin/test: source-only` in its first 10 lines (it needs the source repository's `claude-config/`) skip with a visible `SKIP` line. Each test step has a time limit, `FACTORY_TEST_STEP_TIMEOUT` seconds (default 300): a test step that runs past it is stopped with everything it started and reported as `FAIL <name>: timed out after <n> s`, and the later test steps still run. Its syntax test step also checks, in the source repository or a worktree, that every tracked script under `bin/` with a shebang is 100755 in the git index. It writes nothing under the real `XDG_DATA_HOME`: it runs every test step with a throwaway `XDG_DATA_HOME` and `HOME`, and fails if one writes there. It is also the command the no-mistakes test stage runs, through `.no-mistakes.yaml`, so that file must be present in the checkout the gate watches. CI runs it too: GitHub Actions runs `bin/test` as one step, so keep the `run:` line in `.github/workflows/ci.yml` in step with `commands: test:` in `.no-mistakes.yaml`. Bitbucket Pipelines splits it into two parallel steps to stay inside its 10-minute step limit: `bin/test` with `FACTORY_INSTALL_TEST_NESTED=1` (install-test skips its nested `bin/test`), and `bin/install-test` alone with the same throwaway `HOME` and `XDG_DATA_HOME`, nested run included. Together they cover what one `bash bin/test` covers, so a change to `bin/test` or `bin/install-test` must be reflected in both steps of `bitbucket-pipelines.yml`.

## No stack assumptions

The factory assumes nothing about a project's language, framework, database or hosting. At the start of every job, the foreman surveys the project and writes `jobs/<id>/stack.md`, which records the commands, test setup, migration approach and conventions, each with the file it came from. Every agent works from that file and from the project's own `CLAUDE.md`.

## Layout

The layout has two parts: **Code**, which `bin/install` copies from the source repository into the install directory and replaces on every install, and **State**, which lives only in the install directory and is never touched by an install.

### Code

```
CLAUDE.md                 agent-skill pointers for any session here; points to the factory-rules skill
GLOSSARY.md               the terms used here
claude-config/            (source repository only) source for .claude/; edit here, then re-run bin/install
.claude/                  (install directory) built from claude-config/; `VERSION` holds the source repository's commit at install time
  settings.json           every session here: asks before push/merge/deploy; blocks .env reads and force pushes
  factory-settings.json   bin/factory and bin/start-foreman only: observe-event hooks, a desktop notification on permission prompts (through bin/notify: notify-send, then osascript), accepts cross-session messages
  agents/                 dispatcher, foreman and specialists (the dispatcher, the foreman and pr-shepherd run push-guard; the dispatcher and the foreman also run shell-write-guard; the foreman also runs message-guard and plan-guard)
  skills/                 factory-rules (house rules every factory agent loads)  /feature  /fix-bug  /release  /incident  /improve  decision-page  and vendored skills (see factory-design-vocabulary, factory-domain-modeling, factory-writing-for-agents, factory-bug-reproduction, factory-bug-fixing, factory-code-review, factory-test-quality, factory-merge-summary, factory-task-slicing, factory-spec-questions, factory-retro-lens)
  hooks/path-guard.sh     keeps specialists' writes inside job worktrees (plus jobs/, or only jobs/$FACTORY_JOB/ in a foreman's job), with "tests only", "docs only" and "no tests" limits; the dispatcher writes only jobs/_intake/, instructions.md and a job.md no foreman owns, a foreman only its own job folder and metrics/; implementers, refactorers, test-writers and bug-reproducers may also write in their own session scratchpad and under a TMPDIR in a system temp area, but inside the per-user Claude temp area only in their own scratchpad, whatever TMPDIR is
  hooks/dispatcher-guard.sh  refuses every tool call of a dispatcher session other than the one bin/factory recorded
  hooks/message-guard.sh  lets the foreman's SendMessage carry only the dispatcher nudge, job `<id>`: reread `foreman.state`, to factory-dispatcher
  hooks/plan-guard.sh     after the foreman saves its job's plan.md, shows the test-writer-files findings of `bin/factory-check --plan`, which judges only the plan and runs no git
  hooks/shell-write-guard.sh  refuses the dispatcher's and the foreman's shell commands that write under jobs/, and logs each refusal as a blocked write
bin/factory               launcher: the dispatcher in the tmux session `factory`
bin/jobs                  the index of open jobs (--summary: one line of counts for the status line)
bin/start-foreman         starts (or with --resume or --restart, recovers) an open job's foreman in a window of the tmux session `factory`
bin/cleanup               lists closed jobs (dry run) and, with --yes, removes their worktree, branch, window and folder; keeps unsafe ones unless --force <job-id>
bin/remove-worktree       removes one merged feature or bug job's worktree and branch, keeps its folder; keeps unsafe ones, and keeps the job when tmux can't be read
bin/bitbucket             Bitbucket Cloud calls pr-shepherd and the foreman make in place of gh: test the sign-in, find and open a PR, edit its body, read its CI checks and a failed Pipelines step's log; no merge
bin/close-foreman         closes a job's foreman window, matched by the job it carries (or, for an older window, its exact name; never by prefix, so never another job's); closes nothing and exits 1 when tmux can't be read
bin/foreman-title         prints a foreman window's title from its job's foreman.state; the tmux server runs it on each status refresh
bin/foreman-window-format builds a foreman window's window-list format from your global one, with the title for the name (run by bin/start-foreman)
bin/foreman-state         the only writer of a job's foreman.state (stage, waiting page, finished); notifies you when a page starts waiting
bin/notify                sends one desktop notification: notify-send, then osascript, each within 10 s; exits 0 even when none is sent
bin/project               project registry
bin/new-job               opens a job: job folder, worktree, branch
bin/lavish                decision pages in the browser
bin/render-md             renders markdown documents into decision pages
bin/factory-check, skill-check, assess, improve, observe-event   assessment
bin/install               builds or updates the install directory from the source repository (run there; refused from an install or a linked worktree)
bin/bitbucket-test        checks bin/bitbucket against a local fake Bitbucket API
bin/install-test          checks that bin/install builds the install directory, keeps its state and refuses what it must, and that the installed scripts run from it
bin/test                  runs term-check, config-check, every bin/*-test and bin/*-test.py, and a syntax and mode check of the scripts on the factory itself, each test step within FACTORY_TEST_STEP_TIMEOUT
bin/config-check-test.py  checks that bin/config-check catches a removed push rule, a missing agent and the other drifts it names
bin/push-guard-ci-test.py checks that push-guard allows the pushes pr-shepherd makes and blocks the rest
bin/improve-test          checks that bin/improve rejects skill-list and vendored-skill edits and passes ordinary ones; each `improve apply` it runs on a pty gets IMPROVE_TEST_CHILD_TIMEOUT seconds (default 60) to prompt and exit, or its case fails
bin/job-open-test.py      checks that a job opened by bin/new-job or bin/improve start records its local date and time in job.md
bin/config-check          checks that agents, skills, hooks and settings agree with each other, and that pr-shepherd's and the foreman's instructions keep the PR-title rule (pr-title)
jobs/_template/job.md     the template bin/new-job copies (code, replaced on install)
.github/workflows/ci.yml  (source repository only) GitHub Actions workflow that runs bin/test on every pull request and on pushes to main
bitbucket-pipelines.yml   (source repository only) Bitbucket Pipelines config that runs bin/test, as a plain user, on every pull request, on pushes to main and by hand (custom: test)
```

### State

Lives in the install directory only, is local and not committed, and survives every reinstall.

```
source                    the absolute path of the source repository, written by bin/install; bin/improve and bin/factory-check read it
projects.tsv              registered projects
worktrees/<project>/<id>/ per-job worktree of the project
worktrees/.factory/<id>/  worktree of the source repository for an improvement job
jobs/<id>/                per-job state: job.md, spec.md, plan.md, reviews, notes
metrics/                  events, grades and suggestion closures (local, not committed)
```

## The agents

| Stage | Agent | Tools | Write limits |
|---|---|---|---|
| Orchestration | dispatcher | Read, Bash, Write, Edit, Skill, SendMessage; no Agent | jobs/_intake/, instructions.md, and job.md only while no foreman owns it (hook); no shell writes under jobs/ (hook) |
| | foreman | Agent (specialists only), Read, Bash, Write, Edit, Skill, SendMessage | its own job folder and metrics/ only, never instructions.md, foreman.session or foreman.state (hook); SendMessage only the dispatcher nudge (hook); no shell writes under jobs/ (hook) |
| Requirements | spec-writer | Read-only | none |
| | task-planner | Read-only | none |
| Design | architect | Read, Write | docs only (hook) |
| | api-designer | Read, Write | docs only (hook) |
| Build | implementer | Read, Edit, Bash | |
| | refactorer | Read, Edit, Bash | suite green before and after |
| Quality | test-writer | Read, Write, Bash | tests only (hook) |
| | code-reviewer | Read-only, Bash for git, lint and tests | none |
| | security-reviewer | Read-only, Bash for scanners | none |
| | performance-reviewer | Read-only, Bash | none |
| Bugs | bug-reproducer | Read, Bash, Write | tests only (hook) |
| | bug-fixer | Read, Edit, Bash | anything **except** tests (hook) |
| | fix-validator | Read-only, Bash | none |
| PR and CI | pr-shepherd | Read, Edit, Write, Bash | anything **except** tests (hook); the only agent that pushes |
| Release and ops | release-manager | Read, Bash for git | none |
| | incident-investigator | Read-only (+ logging tools once connected) | none |
| | docs-maintainer | Read, Edit | docs only (hook) |
| Assessment | evaluator | Read-only, Bash | none |
| | observer | Read-only, Bash | none |
| | improver | Read, Edit, Bash | factory instructions in an improvement worktree (hook) |

## Pipelines

- **Feature:** spec-writer → architect (+ api-designer) → task-planner → implementer ∥ test-writer → code-reviewer (Standards) ∥ code-reviewer (Spec) ∥ security-reviewer (∥ performance-reviewer) → fix loop (at most 2 rounds) → docs-maintainer → pr-shepherd (push, PR, CI) → re-review of its commits → **you approve and merge**
- **Bug:** bug-reproducer → bug-fixer → fix-validator (at most 2 rounds) → pr-shepherd (push, PR, CI) → fix-validator on its commits → **you approve and merge**
- **Release:** release-manager → security-reviewer on the release diff → **you approve and deploy**
- **Incident:** incident-investigator → offers to start a bug job

**PR and CI.** pr-shepherd writes `ci.md` in the job folder, and its first line is one of `CI: GREEN`, `CI: NO CI`, `CI: PENDING`, `CI: ESCALATED` or `NO PR: <reason>`. It works with an origin on GitHub (through `gh`) or on Bitbucket Cloud (through `bin/bitbucket`, see **Hooking up your tools**); on any other host it ends with `NO PR`. It waits 3 minutes for checks to appear and 20 minutes for them to finish, and it never reruns a CI run. It fixes only what CI reports, at most 2 CI fix rounds per job. Only `CI: GREEN` is green: the gate says so plainly for `CI: NO CI` and `CI: PENDING`, and the developer chooses on `CI: ESCALATED`. The foreman works out the commits pr-shepherd added and the files they changed, and sends them to re-review. A changed test, CI workflow file or lock file is a blocking finding. Wider tooling config is judged by the reviewers and listed on the gate.

## Guardrails

- Jobs run only for registered projects. `bin/factory` and `bin/new-job` enforce this; `settings.json` asks you before `bin/project add` or `remove`.
- Agents commit only to `factory/<job-id>` branches in the job's worktree. Only `pr-shepherd` pushes, and only a feature or bug job's own `factory/<job-id>` branch, to open a PR and keep it green before the gate. pr-shepherd's own `git -C <worktree> push ... origin factory/<job-id>` pushes run without a prompt because the push-guard gates them; any other push still asks you, and the deny rules still block force, delete, mirror, main and master pushes. The push-guard allows a push only from `agent_type` pr-shepherd and, in a foreman's job, only to `factory/$FACTORY_JOB`. Known limits: the path-guard hook stops Write and Edit on tests but not writes made through the shell (the shell-write-guard covers only the dispatcher's and the foreman's shell writes under `jobs/`, see below); the push-guard recognises a push however its words are spelled, but not one hidden in a quoted string run by another program (`sh -c "..."`, xargs input), an alias, a git alias or a script; and `gh api`, `gh run rerun`, `gh pr review` and direct calls to a host's API are not covered by `settings.json`, so these rely on pr-shepherd's written rules and the re-review of its commits (`bin/bitbucket` itself has no merge, decline or approve command). The push-guard hook runs only in the frontmatter of the dispatcher, the foreman and pr-shepherd, so every other agent is limited only by the ask and deny lists in `settings.json` and its written rules. Frontmatter hooks of a `-p` session run only if the install directory was trusted interactively first. `bin/config-check` enforces that the guardrail line in the `factory-rules` skill names pr-shepherd, that the dispatcher's, the foreman's and pr-shepherd's frontmatter run push-guard on Bash, that the foreman's frontmatter runs message-guard on SendMessage and its instructions keep the exact nudge text message-guard allows, and that `settings.json` keeps the push ask and deny rules. No agent merges, deploys, or runs migrations against anything but a local database. `settings.json` asks you before any other `git push` (pr-shepherd's `factory/*` pushes are allowed), `merge`, `rebase` or `gh pr merge`, and blocks force pushes and reading `.env` files or `~/.netrc`. Deploy commands vary by project, so they're covered by the agents' instructions, not by a settings rule.
- Reviewers have no Write or Edit tools.
- The path-guard hook limits **Write/Edit** calls. Its `code` and `tests` modes also allow writes in the caller's own session scratchpad and under a TMPDIR whose real path is in a system temp area, never inside the factory root, another session's scratchpad or through a link that leads elsewhere. Inside the per-user Claude temp area (`/tmp/claude-<uid>/`) only the caller's own session scratchpad is writable, whatever TMPDIR is: equal to the area, holding it or inside it. The area, session-folder and factory-root checks ignore letter case on every file system, as macOS does, so `/tmp/CLAUDE-<uid>/…` counts as inside the area. The plan-save hook (plan-guard) judges only the plan, through `bin/factory-check --plan`, and runs no git and nothing in the job's worktree; wherever factory-check runs git in a worktree, repository config that can run a command (fsmonitor, hooks, external diffs and diff drivers, textconv, clean and process filters) is switched off, and an install judges with its installed `.claude/hooks/path-guard.sh`. The shell-write-guard hook refuses the dispatcher's and the foreman's shell commands that write under the install directory's `jobs/` folder (redirects, `tee`, `sed -i`, `cp`, `mv`, `rm`, `touch`, `mkdir` and similar, inline python, perl, ruby or node code, and the command inside `sh -c` or `eval`, one level deep), even where Write would be allowed there, and logs each refusal as a blocked write. Specialists' shell writes, and shell writes outside `jobs/`, are not stopped: a shell command can still write a file anywhere the permission settings allow. Known limits of the shell-write-guard, which reads the command text and never runs it:
  - it doesn't see commands hidden in scripts, aliases, functions, `xargs` input or `find -exec`, a script that bash or sh reads from a heredoc, `sh -c` nested two levels deep, or a path built in a variable set earlier in the same command (unless its text still names a `jobs` segment);
  - it compares paths case-sensitively, so on a case-insensitive filesystem a spelling such as `JOBS/` gets through;
  - glob characters, brace expansion and `$'…'` quoting are read as literal text, so a pattern that expands to a path under `jobs/` gets through;
  - command substitution inside double quotes, backticks or an unquoted heredoc body is read as data, not run as a command;
  - a `cd` to a directory it can't resolve (such as `"$PWD/jobs/<id>"`) leaves later relative targets in that command unjudged;
  - wrappers such as `timeout` and `stdbuf`, the shells `dash` and `ksh`, and writers such as `awk` redirects, `sort -o`, `curl -o` and `ruby -i` are not recognised, nor a symlink made earlier in the same command;
  - only `jobs/` and paths below it are judged, so removing or replacing a parent of `jobs/` (such as the install directory) gets through;
  - single-quoted `'$HOME/…'` is read as expanded, the `cd` base ignores subshells, and a `<<` inside arithmetic is read as a heredoc; inline code with a `replace` call or a one-letter string such as `'a'` that names a jobs path can be refused when it only reads;
  - a target it can't resolve is logged as written, so a secret in the same word reaches `metrics/events.jsonl`;
  - a refusal of a write into a job folder that doesn't exist yet is logged with no job, so that job's `guard-retry` check doesn't see it;
  - any internal error allows the call, including a command too large to pass to python as an argument (about 1 MB on macOS, 128 kB per argument on Linux).
- Read-only agents return their output in the reply, and the foreman saves it into the job folder.

## Suggested rollout (from the doc)

Everything is installed, but trust it in this order: **code-reviewer** first (it's read-only and safe), then **/fix-bug**, then **test-writer**, then **security-reviewer**. Use `/feature`, which relies on implementer writing code, once your tests and reviewers catch their mistakes reliably. To switch an agent off, remove its name from the `Agent(...)` list in `claude-config/agents/foreman.md` in the source repository, then run `bin/install`.

## Hooking up your tools

- **An issue tracker (Jira or Linear)** for spec-writer, and **an error tracker or log source** for incident-investigator: add the MCP server with `claude mcp add ...`, then add its tools to that agent's `tools:` line, or add `mcpServers:` to its frontmatter.
- **A project on Bitbucket Cloud:** pr-shepherd opens and watches its PRs with `bin/bitbucket`, which signs in with a Bitbucket API token kept in `~/.netrc`. In your Atlassian account settings, create an API token with scopes for Bitbucket with `read:repository:bitbucket`, `read:pullrequest:bitbucket`, `write:pullrequest:bitbucket` and `read:pipeline:bitbucket`. Add the line `machine api.bitbucket.org login <your Atlassian account email> password <the token>` to `~/.netrc` and run `chmod 600 ~/.netrc`. `bin/bitbucket -C <a checkout of the project> auth` then prints the repository. Without the token, pr-shepherd ends with `NO PR`. Pushing still uses your own git credentials for `bitbucket.org`. Which CI checks a branch requires is not readable with these scopes, so pr-shepherd waits on every reported CI check.
- **Models:** every agent uses `model: inherit`. To save cost, set `model: sonnet` on docs-maintainer, release-manager and task-planner.

## Keeping agents honest

Every job's evaluation grades each agent, and `bin/assess report` shows the averages per agent and factory version. If a reviewer's findings keep being ignored, tighten its instructions or remove it.
