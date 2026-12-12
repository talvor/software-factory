# Inventory of the bin/ commands

Research for issue talvor/software-factory#76 (map #75). Facts only, read from the repo at commit d20f656. Hooks in `claude-config/hooks/` are out of scope for the port, but their calls into `bin/` are listed.

## Counts

`bin/` holds 19 commands (the issue says 21), 16 test files and a `__pycache__` directory: 35 entries. Python (stdlib only): assess, config-check, factory-check, foreman-state, improve, jobs, observe-event, render-md, skill-check, slots, term-check. Bash: factory, start-foreman, close-foreman, new-job, project, install, lavish, test. All 16 tests are Python. Four of them test hooks, not commands: `dispatcher-guard-test`, `path-guard-test`, `push-guard-test`, `push-guard-ci-test.py`. `config-check-test.py` and `job-open-test.py` are named with a `.py` suffix; the others have none.

## Facts common to all commands

- Root location: every command finds the factory root from its own real path (`dirname(dirname(realpath(script)))` in Python, `cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P` in bash). Every `*-test` relies on this by copying the script into a throwaway `<tmp>/factory/bin/` and running it there.
- Job id pattern: `[A-Za-z0-9][A-Za-z0-9._-]*` without `..` (`start-foreman`, `close-foreman`, `foreman-state`, `slots`). `assess` and `factory-check` use `[\w-]+`. `improve` uses `\d{8}-improve-[a-z0-9-]+`. `new-job` slug: `^[a-z0-9]+(-[a-z0-9]+)*$`.
- job.md fields are read with `^- \*\*Name:\*\* ?(.*)$` (several slightly different regexes, see shared logic).
- Error style: `die()` prints `<command>: <message>` to stderr, exit 1. Python `sys.exit("text")` is the same. Usage errors exit 1 everywhere except `slots` (exit 2).
- Tests are all black-box (subprocess a copied script in a temp root) and print `ok  <name>` or `FAIL <name> (<detail>)`, exit 1 if any failed. External programs are stubbed by scripts first on `PATH` (`tmux`, `claude`, `notify-send`, `npx`).
- `bin/test` runs term-check, config-check and every test via `python3 -I -B`, then a `bash -n` / `ast.parse` syntax pass over `bin/*` and `claude-config/hooks/*.sh`. It keeps going after a failure and prints `bin/test: OK` or `bin/test: FAILED (<names>)`.
- On-disk state: `jobs/<id>/{job.md, foreman.session, foreman.state, instructions.md, evaluation.md, ci.md, summary.md, ...}`, `jobs/_dispatcher/session`, `jobs/_template/job.md`, `projects.tsv`, `worktrees/<project>/<id>` and `worktrees/.factory/<id>`, `metrics/{events.jsonl, evaluations.csv, suggestion-closures.csv}`, `.claude/VERSION`, `.claude/` (generated). `.gitignore` ignores `jobs/*` (except the template and README), `projects.tsv`, `worktrees/`, the `metrics/` data files and `.claude/`.

## Table per command

### assess

| Item | Fact |
|---|---|
| Args | `record <job-id>`; `report`; `report --version <v>`; `open-suggestions`; `close-suggestion <job-id> <obs-id> "<reason>"`. Anything else: `sys.exit(__doc__)` (usage text on stderr, exit 1). |
| Reads | `jobs/<id>/evaluation.md` (a fenced `grades` block, or legacy `scores`, lines `agent\|1-5\|pass/weak/fail\|note`), `jobs/<id>/job.md` (`Factory version`), observer output files in `jobs/*/` (headers `O<n> (blocking\|should-fix\|nit)`, `developer-built: <kind>`, `suggestion:` fields; fenced blocks skipped), `metrics/evaluations.csv`, `metrics/suggestion-closures.csv`. |
| Writes | `metrics/evaluations.csv` (header `date,job_id,factory_version,agent,score,verdict,note`; `record` replaces all rows of that job; date is today), `metrics/suggestion-closures.csv` (`date,job_id,observation_id,reason`). |
| External programs | none. |
| Output and exit | `Recorded <n> grades for <job-id>`. `report`: `agent \| factory_version \| jobs \| avg_grade \| fails \| first_graded` rows, or `No grades recorded yet.`. `report --version`: `agent \| before_jobs \| before_avg \| after_jobs \| after_avg`, a `Left out <n> grades with factory version unknown ...` line, failure when the version has no grades or ties on first-graded date. `open-suggestions`: `job \| observation \| severity \| kind \| suggestion`, or `No open suggestions.`. `close-suggestion`: `Closed <job> <obs>`; fails if not a marked observation or already closed. Errors `assess: ...`, exit 1. Control characters are stripped from observation text. |
| Callers | `foreman.md` (6), `observer.md` (1), README (5), `install` (chmod). `config-check` requires the string `bin/assess close-suggestion` in the gate text. |
| Shared logic | job.md field regex; job-id validation. CSV stores and observation parsing are its own. |
| Test | `assess-test`: black-box, writes CSVs and observation files into a temp factory root, runs a copied `bin/assess`. |

### close-foreman

| Item | Fact |
|---|---|
| Args | `<job-id>` exactly one; otherwise `usage: close-foreman <job-id>` exit 1; invalid id: `close-foreman: '<x>' is not a job id` exit 1. |
| Reads and writes | tmux session `factory` only. Lists windows `#{window_id}\t#{window_name}` and kills every window whose name equals the job id exactly (by window id, never by name target). |
| External programs | `tmux` (`has-session -t =factory`, `list-windows -F`, `kill-window -t <id>`). |
| Output and exit | Always `close-foreman: <job>: closed <n> window(s)`, exit 0, also when there is no session or window. |
| Callers | `dispatcher.md` (2), README (1), `install`. `config-check-test.py` asserts the dispatcher text names it and has no `kill-window`. |
| Shared logic | session name `factory`; job-id regex; list windows and match name (also `start-foreman`, `factory`, `jobs`). |
| Test | `foreman-test` (case about line 404: closes only the exact-name window, not a prefix match). Black-box with a `tmux` stub keeping windows in a JSON file. |

### config-check

| Item | Fact |
|---|---|
| Args | none. |
| Reads | `claude-config/agents/*.md`, `claude-config/skills/*/SKILL.md`, `claude-config/settings.json`, `claude-config/factory-settings.json`, `claude-config/hooks/*`, and `bin/factory-check` (its source is parsed with Python `ast` to get the `EXPECTED` dict). Read-only, runs nothing. |
| Writes | none. |
| External programs | none. |
| Output and exit | One line `FAIL <path>[:<line>]: <kind>: <detail>` per problem, exit 1 if any; otherwise `OK: <n> agents, <m> skills, settings and hooks, <k> job types consistent`. An internal error becomes `FAIL config-check: internal: <label>: <error>`. |
| What it checks | frontmatter; read-only agents (READONLY list) have no Write/Edit/MultiEdit/NotebookEdit; the foreman's `Agent(...)` roster equals all agent files except foreman and dispatcher; every agent loads `factory-rules`; skill and agent references exist (`` `x` skill``, `` `/x` ``); the dispatcher has no Agent tool and its frontmatter runs `dispatcher-guard.sh pretool\|session-start`; `settings.json` is plain (no default agent, no hooks); hook paths `$CLAUDE_PROJECT_DIR/...` exist and path-guard modes match; only pr-shepherd may push, only to `factory/<job-id>` (push rules and deny list); the Gate page layout section and the `follow-up.md` field list agree between foreman and dispatcher; every expected job output file (`EXPECTED` in factory-check) is produced by some instruction. |
| Callers | `bin/test` (step), README (3), `install` (chmod). |
| Shared logic | frontmatter and `skills:` list parsing (also `improve`, `skill-check`); `EXPECTED` map owned by `factory-check`. |
| Test | `config-check-test.py`: black-box, runs a copy against throwaway copies of `claude-config/`; 59 report cases; also asserts literal text in `dispatcher.md` and `foreman.md` (`bin/new-job`, `bin/improve start`, `bin/start-foreman`, `bin/close-foreman`, `bin/jobs`, `bin/project resolve`). |

### factory (the tmux launcher)

| Item | Fact |
|---|---|
| Args | none. Any argument: `factory: takes no arguments; start it with bin/factory and name the project in your request to the dispatcher`, exit 1. |
| Reads | `jobs/_dispatcher/session` (`session_id=`), env, and (as claude arguments) `.claude/factory-settings.json` and `.claude/skills/factory-rules/SKILL.md`. |
| Writes | `jobs/_dispatcher/session` (`window=factory:dispatcher`, `session_id=<uuid>`, `name=factory-dispatcher`, `started=YYYY-MM-DD HH:MM`; written to `.tmp` then `mv`). tmux options on `=factory:`: `status-interval 30`, `status-right-length 80`, `status-right "#('<root>/bin/jobs' --summary)"`; window option `remain-on-exit on`. |
| External programs | `tmux` (has-session, list-windows, kill-window, new-session or new-window on a placeholder `cat`, move-window, set-option, respawn-window, select-window, switch-client, `exec attach-session`); `claude agents --json` (checks the recorded session is not running elsewhere) and `claude --agent dispatcher --session-id <uuid> --name factory-dispatcher --settings .claude/factory-settings.json --append-system-prompt-file .claude/skills/factory-rules/SKILL.md -- "Start-up: show the index (bin/jobs) and do the catch-up."` under `env -u FACTORY_PROJECT -u FACTORY_TARGET_REPO -u FACTORY_JOB -u <11 CLAUDE vars>`; `python3 -I -c` for a uuid and for a JSON check; `sed`, `head`, `date`. |
| Output and exit | When it starts a dispatcher: `factory: dispatcher started in tmux window factory:dispatcher, session <uuid>`; nothing when one is live. Then `exec tmux attach-session -t =factory`, or `tmux switch-client -t =factory` when `$TMUX` is set. A dead dispatcher window (pane_dead=1) is killed first. Refuses (exit 1) with a message naming `jobs/_dispatcher/session` when the recorded session still runs outside its window. |
| Callers | The developer (README, 7). Text in `dispatcher.md` (5), `foreman.md` (1), `observer.md` (1), `factory-rules` skill (1), GLOSSARY (1); messages in `dispatcher-guard.sh` and `path-guard.sh`. No `settings.json` rule. `config-check` mentions it only in a comment. |
| Shared logic | session name `factory`; window live/dead logic and placeholder-then-respawn (same in `start-foreman`); the CLAUDE_CODE_* variable scrub list (same list in `start-foreman`); record file via tmp and rename; claude launch flags; uuid; `claude agents --json` (also `jobs`). |
| Test | `factory-test`: black-box, copy of the script in a temp root; `tmux` stub keeps a made-up server in a JSON file and runs a respawned window's command at once; `claude` stub records cwd, args and env, or prints made-up sessions for `agents --json`; 45 cases. |

### factory-check

| Item | Fact |
|---|---|
| Args | `<job-id>` (`[\w-]+`); otherwise `usage: factory-check <job-id>` exit 1. No job.md: `factory-check: no job.md for <id>` exit 1; unsupported type likewise. |
| Reads | `jobs/<id>/job.md` (Type, Status, Worktree, Branch, Project path, Opened, Factory version, base), per-type output files (`EXPECTED`: feature `spec.md design.md plan.md build-notes.md review-code-standards.md review-code-spec.md review-security.md summary.md`; bug `repro.md fix.md validation.md summary.md`; release `release.md review-security.md`; incident `incident.md`), the Log table (stack.md ordering), `summary.md` (PR URL, `Closes/Fixes/Resolves #n`), `ci.md` (first line one of `CI: GREEN`, `CI: NO CI`, `CI: PENDING`, `CI: ESCALATED`, `NO PR:`), `foreman.session`, `foreman.state`, `instructions.md`, `metrics/events.jsonl`, the worktree via git. |
| Writes | none. |
| External programs | `git -C <path> ...` (rev-parse, diff, status, branch, show-ref, `cat-file -e <ver>^{commit}:claude-config/agents/pr-shepherd.md`). |
| Output and exit | Lines `<LEVEL> <check>: <detail>`, LEVEL in `FAIL`, `WARN`, `INFO`; then `RESULT: OK` or `RESULT: FAILED`; exit 1 iff any FAIL. Check names: self-job, request, log, timestamps, status, stack-order, output, worktree, branch, uncommitted, base, read-only-job, test-deleted, secret-file, test-skipped, pr, pr-branch, closes, ci-record, foreman, foreman-session, foreman-owner, foreman-instructions, foreman-state, plus one line per event type counted from `metrics/events.jsonl` for the job (`PathGuardBlock` and `PushGuardBlock` as WARN, others INFO, `<agent> x<n>`; `SubagentStop` excluded). |
| Callers | `foreman.md` (2), `dispatcher.md` (1), `observer.md` (1), `factory-retro-lens` skill (1), `factory-rules` skill (1), README (2), `install`, `push-guard.sh` comment. `config-check` reads its source for `EXPECTED`. |
| Shared logic | job.md field regex and Log table parse; the STATUSES list; `events.jsonl` record shape; timestamp format; `git(repo, *args)` helper. |
| Test | `factory-check-test`: black-box, copy of the script in a temp root with generated job folders and real git repos; no stubs. |

### foreman-state

| Item | Fact |
|---|---|
| Args | `<job-id> key=value [key=value ...]`, keys `stage`, `waiting`, `waiting_since`, `finished`. Fewer than 2 args: `foreman-state: usage: foreman-state <job-id> key=value [key=value ...]`. Bad id, missing job.md, not key=value, unknown key, line break in a value: `foreman-state: <message>` exit 1. |
| Reads | `jobs/<id>/job.md` (existence), `jobs/<id>/foreman.state`. |
| Writes | `jobs/<id>/foreman.state`: four lines `stage=`, `waiting=`, `waiting_since=`, `finished=` in that order, written to a temp file `.foreman.state.*` in the job folder and renamed over. Keys not given keep their value. `waiting_since` is set to now (`%Y-%m-%d %H:%M`) when `waiting` becomes a new non-empty page and none is given; cleared when `waiting` is cleared. |
| External programs | `notify-send "<job-id>: waiting on <page>"` (10 s timeout), only when a new waiting page is recorded. If it fails: `foreman-state: could not send the notification for <page>` on stderr, exit stays 0. |
| Output and exit | No stdout; exit 0 on success. |
| Callers | `foreman.md` (3), `dispatcher.md` (3, reads the file), `observer.md` (1), README (1), `install`, `path-guard.sh` (blocks direct writes to foreman.state, foreman.session and instructions.md; message says "use bin/foreman-state"). `jobs`, `slots` and `factory-check` read the file. |
| Shared logic | foreman.state key=value parse (re-implemented in `jobs`, `slots`, `factory-check`); job-id regex; timestamp format. |
| Test | `foreman-test` (77 cases shared with `start-foreman`, `close-foreman` and the Notification hook): black-box with `notify-send`, `claude`, `tmux` stubs. |

### improve

| Item | Fact |
|---|---|
| Args | `start <slug>`, `check <id>`, `diff <id>`, `apply <id>`, `discard <id>`; anything else `sys.exit(__doc__)` (usage on stderr, exit 1). id must match `\d{8}-improve-[a-z0-9-]+` (`improve: invalid improvement id`). |
| Reads | git of the factory root (`merge-base HEAD <branch>`, `diff --raw --no-renames`, `show <ref>:<path>`, `diff -U0`), `projects.tsv` (name and path columns, to forbid project terms in added text), `jobs/<id>/job.md` Status. |
| Writes | `start`: git worktree `worktrees/.factory/<id>` on branch `improve/<id>`, and `jobs/<id>/job.md` (Type improve, Worktree, Branch, Status new, Opened, empty `## Decisions by the developer` and `## Log`). `apply`: `git merge --no-ff -m "Apply factory improvement <id>"`, runs `bash bin/install`, removes the worktree, `git branch -d`, sets job.md Status (`applied`) and appends a Log row `\| <time> \| cleanup \| developer \| <outcome> \| job.md \|`. `discard`: removes the worktree (`--force`), prunes, `git branch -D`, Status `discarded`. |
| External programs | `git` (many), `bash bin/install`, `bin/slots running` (subprocess by path). |
| Output and exit | `start`: stdout `job_id=`, `job_dir=`, `worktree=`, `branch=` (the dispatcher reads these); stderr note `improve: note: uncommitted instruction changes are not in the worktree`. `check`: `FAIL <problem>` lines and exit 1, or `OK: the change stays within what may be rewritten`. `diff`: `git diff HEAD...<branch>`. `apply`: refuses unless stdin is a tty (`improve: apply must be run by the developer in a terminal`); runs `check`; lists running foremen and asks `Apply anyway? [y/N]`; requires a clean tree (excluding `metrics`); prints the diff; asks `Merge <branch> into <current>? [y/N]`; success text `Applied. Restart running factory sessions to pick it up. Undo with: git revert -m 1 HEAD && bash bin/install`. If the reinstall fails after the merge, Status stays `applied` and the exit is non-zero. End of input at a prompt: `improve: not applied`. Warnings: `improve: warning: ...` on stderr. |
| Check rules | locked agents `evaluator`, `observer`, `improver`; only edits (git state `M`, same mode) to `claude-config/agents/<n>.md` or `claude-config/skills/{feature,fix-bug,release,incident,factory-rules}/SKILL.md`; any skill outside WORKFLOW_SKILLS is locked; frontmatter and `skills:` list unchanged; locked sections in `factory-rules`, `dispatcher.md`, `foreman.md`; no added line with `` !` `` or a ```` ```! ```` fence; no registered project name or path in added lines. |
| Callers | `dispatcher.md` (5), `foreman.md` (9), `improver.md` (2), `improve` skill (2), `factory-rules` skill (1), `path-guard.sh` (1), README (7), `install`, `jobs` (prints `bin/improve apply <id> (or bin/improve discard <id>)` in the index), `settings.json` deny `Bash(bin/improve apply *)`. |
| Shared logic | WORKFLOW_SKILLS (copy of `WORKFLOW` in `skill-check`, comment says keep in step); job.md Status and Log editing; frontmatter parsing; statuses `applied`, `discarded`; `git(repo, *args)` helper (also `factory-check`); sibling scripts `bin/slots` and `bin/install`. |
| Test | `improve-test` (check, apply and discard scenarios; temp git repo, a stub `bin/install` and `bin/slots` written into it; a pty for apply); `job-open-test.py` (`improve start` job.md `Opened` in two time zones). Black-box. |

### install

| Item | Fact |
|---|---|
| Args | none (ignored). |
| Reads and writes | Deletes `.claude/agents`, `.claude/skills`, `.claude/hooks`; `cp -R claude-config/. .claude/`; writes `.claude/VERSION` = `git rev-parse --short HEAD` (or `unknown`), plus `-dirty` when `git status --porcelain -- CLAUDE.md claude-config` is non-empty; `chmod +x` on a hardcoded list of 17 bin scripts and `.claude/hooks/path-guard.sh`. |
| External programs | `git`, `cp`, `rm`, `chmod`, `ls`, `wc`. |
| Output and exit | `Installed <n> agents and <m> skills into <root>/.claude`, then two hint lines naming `bin/project add <path-to-repo>` and `bin/factory`. `set -e`. |
| Callers | README (3), `improve apply` (runs it; names it in the undo hint), `skill-check` (error text "run bin/install"), `foreman.md` (2), `.gitignore` comment. |
| Shared logic | `.claude/VERSION` format, read by `jobs` (factory-changed marker), `new-job` (`Factory version`). The chmod list is a copy of the command list; it omits `install`, `config-check-test.py` and all tests except `improve-test`. |
| Test | none (stubbed inside `improve-test`). |

### jobs

| Item | Fact |
|---|---|
| Args | none (index) or `--summary`; otherwise `usage: jobs [--summary]` exit 1. |
| Reads | `jobs/*/job.md`, `foreman.session`, `foreman.state`, `ci.md` (PR URL), `.claude/VERSION`; `tmux list-windows -t =factory -F '#{window_name}\t#{pane_dead}'`; `claude agents --json` (a list, or a dict with `agents` or `sessions`; fields `sessionId`, `status`, `waitingFor`; 20 s timeout). |
| Writes | none. |
| External programs | `tmux`, `claude` (both optional: failure gives no windows or unknown sessions). |
| Output and exit | Four groups in order, each `TITLE (n)` then lines `  <age>  <job-id>  <detail>`: `WAITING ON YOU`, `AWAITING YOUR MERGE`, `NEEDS ATTENTION`, `RUNNING`; oldest first in each. Age `<n>m`, `<n>h` (under 48 h), `<n>d`. Detail is `<type> <project or (factory)>  <text>` with fixed texts: `escalated`; `bin/improve apply <id> (or bin/improve discard <id>)`; PR URL or branch; `approve and deploy`; `queued`; `no foreman, status <s>`; `foreman finished (<f>), status <s>`; `dead: window gone`; `dead: Claude process exited`; `jobs/<id>/<page>`; `approval in window`; `<what> in window`; `stalled: idle with no page waiting`; `after <stage>`, `<status>` or `starting`; suffix `  [factory changed: <a> -> <b>]`. `--summary`: `N waiting · N merge · N attention · N running` (middle dot). Closed statuses (`merged applied done discarded abandoned`) and `_` or `.` prefixed folders are omitted. Exit 0 except on usage. |
| Callers | `dispatcher.md` (7; shows it verbatim at start-up), `observer.md` (1), the feature, fix-bug, improve, incident and release skills (1 each), README (5), GLOSSARY (1), `install`; `factory` (tmux status line and the start-up prompt text). |
| Shared logic | CLOSED set (copy in `slots`); job.md field regex; foreman.state and foreman.session parse; tmux window listing for `factory`; `claude agents --json` read; `STAMP` parse; last Log row time. |
| Test | `jobs-test`: black-box, temp root with job folders in every state; `tmux` and `claude` stubs read JSON from files; 43 cases. |

### lavish

| Item | Fact |
|---|---|
| Args | Passthrough: `<page.html>`, `poll <page.html>`, anything else for the tool. First argument `share`: `lavish: 'share' is disabled in the factory; job pages must stay on this machine` on stderr, exit 1. |
| Reads and writes | Nothing itself. Env: `LAVISH_AXI_VERSION` (default `0.1.100`); sets `LAVISH_AXI_TELEMETRY=0`. |
| External programs | `exec npx -y "lavish-axi@${LAVISH_AXI_VERSION:-0.1.100}" "$@"`. Output and exit code are the tool's. |
| Callers | `decision-page` skill (10), `factory-rules` skill (1), `foreman.md` (1), README (2), `install`; `start-foreman` (recovery prompt names `bin/lavish poll`); `settings.json` deny `Bash(bin/lavish share *)` and `Bash(npx *lavish-axi* share *)`. |
| Shared logic | none. |
| Test | `foreman-test` (the `share` refusal and the pinned version, with an `npx` stub). Black-box. |

### new-job

| Item | Fact |
|---|---|
| Args | `<feature\|bug\|release\|incident> <slug> [--project <name\|path>] [--base <ref>]`. Project defaults to `$FACTORY_PROJECT`, then `$FACTORY_TARGET_REPO`. Bad usage: `usage: new-job ...` exit 1. Slug error: `new-job: slug must be lowercase words joined by hyphens, got '<slug>'`. |
| Reads | `bin/project resolve <project>` (subprocess; its `name<TAB>path` line), `jobs/_template/job.md`, `.claude/VERSION`, git of the project (`rev-parse --git-dir`, `symbolic-ref -q --short refs/remotes/origin/HEAD`, `show-ref --verify refs/heads/<c>` over remote head, `main`, `master`; `rev-parse --verify <base>^{commit}`; `status --porcelain`). |
| Writes | `worktrees/<project>/<job-id>` via `git worktree add -q -b factory/<job-id> <path> <commit>` (feature, bug) or `--detach` (release, incident); `jobs/<job-id>/job.md` from the template with placeholders replaced (`<job-id>`, the type alternatives, `<project-name>`, `<repo-path>`, `<worktree-path>`, `<branch>`, `<base>` as `<base> @ <commit>`, `<factory-version>`, the status alternatives replaced by `new`, `<YYYY-MM-DD HH:MM>`). Job id is `$(date +%Y%m%d)-<slug>`. Branch value for read-only types: `none (detached)`. |
| External programs | `git`, `date`, `bin/project`. |
| Output and exit | stdout seven lines `job_id=`, `job_dir=`, `project=`, `repo=`, `worktree=`, `branch=`, `base=` (the dispatcher parses them). git's worktree output goes to stderr. Stderr note `new-job: note: <repo> has uncommitted changes; they are not in the worktree`. Errors `new-job: ...` exit 1: no project, registered path no longer a git repo, cannot determine the default branch, unknown base ref, job or worktree already exists. `project resolve`'s own error text passes through. |
| Callers | `dispatcher.md` (3), `foreman.md` (1, as a prohibition), `observer.md` (1), feature, fix-bug, incident and release skills (1 each), `factory-rules` skill (1), README (4), `install`, `path-guard.sh` comment, `start-foreman` message text. |
| Shared logic | `project resolve` (called through its command line); the job.md template fields; job id and Opened timestamp format; `.claude/VERSION`; default-branch detection. |
| Test | `job-open-test.py` (black-box: `new-job` for a throwaway project in two time zones, checks `Opened`). `config-check-test.py` asserts instruction text only. No other direct test of its arguments or errors. |

### observe-event

| Item | Fact |
|---|---|
| Args | Optional first argument: the event name (default: `hook_event_name` from stdin, else `unknown`). Reads a hook JSON payload on stdin (`tool_input`, `last_assistant_message`, `cwd`, `agent_type`, `session_id`, `tool_name`, `error`, `hook_event_name`). |
| Reads | stdin; env `FACTORY_JOB`; `jobs/<id>` directory existence for job ids matched in the payload text (`\d{8}-[a-z0-9]+(?:-[a-z0-9]+)*`). |
| Writes | Appends one JSON line to `metrics/events.jsonl` (creates `metrics/`): `time` (local ISO with offset, to seconds), `event`, `agent` (`agent_type` or `unknown`), `job` (`FACTORY_JOB`, else the matched id, else null), `session`; for every event except `SubagentStop` also `tool`, `target` (`file_path`, else the first word of `command`) and `error` (first line, 160 chars). |
| External programs | none. |
| Output and exit | Never blocks: an exception prints `observe-event: <exc>` on stderr; the exit code is always 0. |
| Callers | `claude-config/factory-settings.json` hooks `PostToolUseFailure` (matcher `*`), `PermissionDenied` (`*`), `SubagentStop` (`*`), each `python3 -I "$CLAUDE_PROJECT_DIR/bin/observe-event" <Event>`. `path-guard.sh` (line 91) pipes a payload to `python3 -I "$factory/bin/observe-event" PathGuardBlock`, `push-guard.sh` (line 116) to `... PushGuardBlock`, both with `2>/dev/null`. README (1), `install`. `factory-check` and the observer read the file. `config-check` checks that `$CLAUDE_PROJECT_DIR/<path>` hook paths exist (so `bin/observe-event` must exist) and that `settings.json` has no hooks. |
| Shared logic | `events.jsonl` record shape (read by `factory-check`); job-id pattern. |
| Test | `observe-event-test`: black-box, payloads on stdin to a copied script in a temp root with two job folders. The hook tests do not exercise it (path-guard-test uses a root without `bin/`; push-guard tests set `PUSH_GUARD_NO_LOG=1`). |

### project

| Item | Fact |
|---|---|
| Args | `add <path> [name]`, `list`, `remove <name>`, `resolve <name\|path>`, `exclusive <name> [on\|off]`; anything else: `usage: project add <path> [name] \| list \| remove <name> \| resolve <name\|path> \| exclusive <name> [on\|off]` exit 1. |
| Reads and writes | `projects.tsv` at the root: `name<TAB>path[<TAB>exclusive]`. `add` appends `name\tpath`; `exclusive on\|off` and `remove` rewrite via awk to `.tmp` then `mv`. |
| External programs | `git` (`rev-parse --show-toplevel`, `--git-dir`, `--git-common-dir`, `rev-parse --verify -q HEAD`), `awk`, `cd`/`pwd -P`, `basename`. |
| Output and exit | `add`: `Registered '<name>' -> <path>`. `list`: the file as is, or on stderr `No projects registered. Add one with: bin/project add <path>` (exit 0). `exclusive`: `<name>: exclusive` or `<name>: not exclusive`. `remove`: `Removed '<name>' (the repository, its branches and worktrees are untouched)`. `resolve`: `name<TAB>path` on stdout (the third column is never printed), or `project: '<x>' is not a registered project. The developer can register it with: bin/project add <path>` exit 1. `add` errors: not a git repo; linked worktree (register the main checkout); no commits; tab or newline in the path; invalid name (`^[A-Za-z0-9_][A-Za-z0-9._-]*$`); path already registered; name taken. `resolve` takes a name, or any path inside a registered checkout (reduced to the git top level, `pwd -P`). |
| Callers | `new-job` (calls `resolve`), `dispatcher.md` (3), `foreman.md` (2), feature, fix-bug, incident and release skills (2 each), `factory-rules` skill (1), README (7), GLOSSARY (1), `install`, `slots` comment. `settings.json` `ask`: `Bash(bin/project add *)`, `Bash(bin/project remove *)`, `Bash(bin/project exclusive *)` (`list` and `resolve` are not listed). |
| Shared logic | `projects.tsv` format (the exclusive column is also parsed in `slots`; name and path in `improve`); git top-level and linked-worktree detection. |
| Test | `project-test`: black-box, real git repos in a temp dir; 12 cases about `exclusive` and that column 3 does not leak into `list` or `resolve`. `add`, `remove` and `resolve` error texts have no direct test (`job-open-test.py` uses them). |

### render-md

| Item | Fact |
|---|---|
| Args | `<page.html>`. The page holds blocks `<!-- md <path relative to the page> -->` ... `<!-- /md -->`. |
| Reads | the page; each named `.md` file (must end `.md` and lie under `jobs/` or `worktrees/` of the root, else `render-md: <name>: only .md files under jobs/ or worktrees/ can be included`). |
| Writes | the page in place: each block body becomes `<article class="md" data-source="<path relative to root>">converted html</article>`; a `<style>` block (CSS `.md ...`) is inserted before the first article only; tables are wrapped in a `.md-table` div. |
| External programs | `npx -y markdown-it@14.1.0 --no-html` (markdown on stdin, HTML on stdout). |
| Output and exit | `Rendered <n> document(s) into <path relative to root>`. Errors `render-md: ...` exit 1: no block in the page, bad path, or converter output with a tag outside the allowlist (`a blockquote br code em h1-h6 hr img li ol p pre s strong table tbody td th thead tr ul`) or an attribute outside it (`a: href title; img: src alt title; code: class; ol: start; td, th: style`). The sanitiser is built on Python `html.parser.HTMLParser`. |
| Callers | `foreman.md` (1), `decision-page` skill (2), README (2), `install`. |
| Shared logic | none. |
| Test | none; not a step in `bin/test`. |

### skill-check

| Item | Fact |
|---|---|
| Args | optional `[config-dir]` (default `<root>/.claude`). Env `SKILL_CHECK_PLUGINS` (default `~/.claude/plugins/cache`). |
| Reads | `<config>/agents/*.md` (`skills:` list, `tools:`), `<config>/skills/*/SKILL.md`, plugin skill names under the plugins folder. Missing config: `skill-check: no installed configuration at <config> (run bin/install)` exit 1. |
| Writes | none. |
| External programs | none. |
| Output and exit | `<LEVEL> <check>: <detail>`; `RESULT: OK` or `RESULT: FAILED`; exit 1 iff FAIL. Rules: at most 2 vendored skills per agent (`MAX_SKILLS`); only `dispatcher` and `foreman` may hold the Skill tool; a vendored skill needs `name` equal to its folder, no `disable-model-invocation`, a description saying "for factory agents", `Source skill:`, `Commit: <sha>`, `Licence: MIT ... Copyright`, no mention of trackers, labels or set-up, and no name clash with a plugin skill. Workflow set: `feature fix-bug improve incident release decision-page factory-rules`. |
| Callers | README (1), `install`; `improve` comment about keeping `WORKFLOW_SKILLS` in step. `bin/test` runs only its test, not the command itself. |
| Shared logic | the WORKFLOW set (copy in `improve`); frontmatter and skills-list parse (also `improve`, `config-check`). |
| Test | `skill-check-test`: black-box, a temp config folder per case, no plugin skills. |

### slots

| Item | Fact |
|---|---|
| Args | `limit`; `running`; `check <job-id>`; `next`; anything else: `usage: slots limit \| running \| check <job-id> \| next` on stderr, exit 2. |
| Reads | `jobs/*/job.md` (Type, Project, Status, Opened), `foreman.session` (existence), `foreman.state` (`finished`), `projects.tsv` (third column `exclusive`). |
| Writes | none. |
| External programs | none. |
| Output and exit | `limit`: `3` (constant `LIMIT`). `running`: unfinished job ids, one per line (a job counts from `foreman.session` until `finished` is set or its Status is closed). `next`: queued job ids to start now, oldest first by (`Opened`, id). `check <id>`: `start`, or `queue: <n> of 3 foremen unfinished`, or `queue: project <p> is exclusive and has a foreman running`; an id that is not an open job without a foreman: `slots: '<id>' is not an open job without a foreman`, exit 1. Improvement jobs have no project. |
| Callers | `dispatcher.md` (4: `check`, `next`, `limit`), `improve apply` (`running`, split on whitespace), README (1), GLOSSARY (1), `install`; comments in `jobs`. |
| Shared logic | CLOSED set (copy in `jobs`); job.md field regex; foreman.state parse; `projects.tsv` third column. |
| Test | `slots-test`: black-box, temp root with job folders and a projects.tsv; no stubs. |

### start-foreman

| Item | Fact |
|---|---|
| Args | `<job-id> [--resume \| --restart]`; otherwise `usage: start-foreman <job-id> [--resume \| --restart]` exit 1. Modes `start`, `resume`, `restart`. |
| Reads | `jobs/<id>/job.md` (Type, `Project path`, via `^- \*\*Name:\*\* *`), `jobs/<id>/foreman.session` (`session_id=`), tmux windows, and (as claude arguments) `.claude/factory-settings.json` and `.claude/skills/factory-rules/SKILL.md`. |
| Writes | `jobs/<id>/foreman.session` (`window=factory:<job>`, `session_id`, `name=<job>`, `started=YYYY-MM-DD HH:MM`, `mode=`; via `.tmp` and `mv`); a tmux window named by the job id with `remain-on-exit on`; session `factory` is created detached if missing. |
| External programs | `tmux` (has-session, list-windows, kill-window for dead windows, new-window or new-session on placeholder `cat`, set-option, respawn-window); `claude --agent foreman (--session-id <uuid> \| --resume <id>) --name <job> --settings .claude/factory-settings.json --append-system-prompt-file .claude/skills/factory-rules/SKILL.md [--add-dir <project>] -- "<prompt>"` under `env -u FACTORY_PROJECT -u FACTORY_TARGET_REPO -u <11 CLAUDE vars> FACTORY_JOB=<job> [FACTORY_PROJECT=<project path>]`; `python3 -I -c` for a uuid; `sed`, `date`. |
| Output and exit | `start-foreman: <job>: foreman (<mode>) in tmux window factory:<job>, session <uuid>. Watch it with: tmux attach -t factory`, exit 0. Errors `start-foreman: ...` exit 1: not a job id; no job.md ("open the job first (bin/new-job or bin/improve start)"); Project path not a folder (non-improve jobs); start with an existing record ("use --resume or --restart"); resume or restart with no record; a live pane in the job's window ("a foreman is still running in factory:<job>; ..."); no `session_id` to resume. Three prompt texts are part of the behaviour: start `Run job <job>`; resume and restart are long recovery prompts naming `jobs/<job>/job.md`, `foreman.state`, `instructions.md`, `bin/lavish poll`, and a Log row with Stage `recovery`. Improvement jobs (`Type: improve`) get no `FACTORY_PROJECT` and no `--add-dir`. |
| Callers | `dispatcher.md` (10), `foreman.md` (3), `observer.md` (1), feature, fix-bug, improve, incident and release skills (1 each), README (4), `install`; comments in `path-guard.sh`, `close-foreman`, `factory`, `slots`, `factory-check`. |
| Shared logic | tmux window listing and placeholder-respawn pattern; claude env scrub list; session name `factory`; uuid; job.md field read; foreman.session format (read by `jobs`, `slots`, `factory-check`). |
| Test | `foreman-test`: black-box with `claude`, `tmux`, `notify-send` stubs that record args, env and cwd; 77 cases together with `foreman-state` and `close-foreman`. |

### term-check

| Item | Fact |
|---|---|
| Args | none. |
| Reads | `CLAUDE.md`, `README.md`, `bin/` (recursive; skips `bin/term-check` itself and `__pycache__`), `claude-config/`, `jobs/_template/`. |
| Writes | none. |
| External programs | none. |
| Output and exit | `FAIL <rel>:<line>: '<word>' -> <instead>` per hit, exit 1; else `OK: no avoided terms found`. Avoided (whole word, case-insensitive): target repo, subagent(s), self-assessment, scorecard, review page(s), lavish page(s), human(s), human-review. A line containing `FACTORY_TARGET_REPO`, `awaiting-human`, `Decisions by the human`, `SubagentStop` or `LEGACY_AGENT = "human"` is skipped. It scans `bin/`, so test text is checked too. |
| Callers | `bin/test` (step), `install` (chmod). Not in the README. |
| Shared logic | none. |
| Test | none directly; `bin/test` runs it on the repo. |

### test

| Item | Fact |
|---|---|
| Args | none. |
| Behaviour | Runs from the root whatever the cwd; sets `PYTHONDONTWRITEBYTECODE=1`; steps in order: term-check, config-check, config-check-test, improve-test, assess-test, job-open-test, push-guard-test, push-guard-ci-test, path-guard-test, observe-event-test, factory-check-test, factory-test, foreman-test, jobs-test, dispatcher-guard-test, skill-check-test, slots-test, project-test, syntax. Each prints `== <step>`; it continues after a failure. |
| Output and exit | `bin/test: OK` exit 0, or `bin/test: FAILED (<names, comma-separated>)` exit 1. |
| Callers | `.github/workflows/ci.yml` (`run: bash bin/test`, with the comment "Keep in step with commands: test: in .no-mistakes.yaml"); `.no-mistakes.yaml` (`commands:` `test: bash bin/test`); README (3); `factory-retro-lens` skill (1); `install` (chmod). |
| Shared logic | none. Its header comment repeats the step list. |
| Test | none. |

## Shared logic that wants a common Go package

Each item names the commands that carry their own copy today.

1. Factory root resolution (from the executable, overridable so tests can use a temp root): every command.
2. Job id validation and the job folder layout (`jobs/<id>/` and its files; `jobs/_*` and `.`-prefixed folders skipped): `start-foreman`, `close-foreman`, `foreman-state`, `slots`, `jobs`, `assess`, `factory-check`, `improve`, `new-job`, `observe-event`. Three different id regexes exist.
3. job.md field read (`- **Name:** value`), Status line rewrite, Log table parse and Log-row append, Opened timestamp `YYYY-MM-DD HH:MM`: `jobs`, `slots`, `factory-check`, `improve`, `new-job`, `start-foreman`, `assess`. The regex differs slightly between scripts (`? ` versus ` `, trailing space handling).
4. Closed-status set `{merged, applied, done, discarded, abandoned}` and the statuses list: `jobs`, `slots` (comments say keep in step), `factory-check` (`STATUSES`), `improve`.
5. `foreman.state` and `foreman.session` formats (`key=value` lines, atomic rewrite by temp file and rename): written by `foreman-state`, `start-foreman`, and (for the dispatcher record) `factory`; read by `jobs`, `slots`, `factory-check`.
6. `projects.tsv` (name, path, optional `exclusive`; list, resolve, exclusive; top-level and linked-worktree detection): `project`, `new-job` (via `project resolve`), `slots`, `improve`.
7. tmux session `factory` and window handling (list windows with id, name, pane_dead; live versus dead; kill by id; placeholder window then `respawn-window`; `remain-on-exit`): `factory`, `start-foreman`, `close-foreman`, `jobs`.
8. Claude launch: environment scrubbing (the same CLAUDE_* variables plus `FACTORY_*`), flags `--agent --session-id --name --settings --append-system-prompt-file --add-dir`, and the `claude agents --json` parse: `factory`, `start-foreman`, `jobs`.
9. Git helper (`git -C <dir> ...`, capture stdout, error handling) and default-branch detection: `new-job`, `improve`, `factory-check`, `project`.
10. Frontmatter and `skills:` list parsing, and the workflow-skill set: `improve`, `skill-check`, `config-check`.
11. Event log record (`metrics/events.jsonl`: time, event, agent, job, session, tool, target, error): written by `observe-event`, read by `factory-check`; invoked by hooks.
12. Factory version stamp `.claude/VERSION`: written by `install`, read by `new-job`, `jobs`.
13. Error and usage convention (`<cmd>: <message>` on stderr; usage exits 1 except `slots` 2; `sys.exit(__doc__)` prints the whole docstring in `assess` and `improve`).
14. Sibling-script calls by path today: `new-job` runs `bin/project`; `improve` runs `bin/slots` and `bin/install`; `factory` puts `bin/jobs --summary` in the tmux status line. Tests stub `tmux`, `claude`, `notify-send` and `npx` on `PATH`.

## Callers outside bin/ that name each command

Counts are literal `bin/<command>` occurrences from a repo-wide search (agents in `claude-config/agents`, skills in `claude-config/skills`).

| Command | Agents | Skills | Hooks and settings | Docs and CI |
|---|---|---|---|---|
| assess | foreman (6), observer (1) | - | - | README (5) |
| close-foreman | dispatcher (2) | - | - | README (1) |
| config-check | - | - | - | README (3) |
| factory | dispatcher (5), foreman (1), observer (1) | factory-rules (1) | `dispatcher-guard.sh` messages (5); `path-guard.sh` message (1) | README (7), GLOSSARY (1) |
| factory-check | dispatcher (1), foreman (2), observer (1) | factory-retro-lens (1), factory-rules (1) | `push-guard.sh` comment | README (2) |
| foreman-state | dispatcher (3), foreman (3), observer (1) | - | `path-guard.sh` (2: message and comment) | README (1) |
| improve | dispatcher (5), foreman (9), improver (2) | improve (2), factory-rules (1) | `path-guard.sh` (1); `settings.json` deny `Bash(bin/improve apply *)` | README (7) |
| install | foreman (2) | - | - | README (3), `.gitignore` |
| jobs | dispatcher (7), observer (1) | feature, fix-bug, improve, incident, release (1 each) | `factory` status line | README (5), GLOSSARY (1) |
| lavish | foreman (1) | decision-page (10), factory-rules (1) | `settings.json` deny `Bash(bin/lavish share *)` and `Bash(npx *lavish-axi* share *)` | README (2) |
| new-job | dispatcher (3), foreman (1), observer (1) | feature, fix-bug, incident, release (1 each), factory-rules (1) | `path-guard.sh` (comment) | README (4) |
| observe-event | - | - | `factory-settings.json` hooks PostToolUseFailure, PermissionDenied, SubagentStop; `path-guard.sh` and `push-guard.sh` pipe blocks into it | README (1) |
| project | dispatcher (3), foreman (2) | feature, fix-bug, incident, release (2 each), factory-rules (1) | `settings.json` ask `Bash(bin/project add *)`, `remove *`, `exclusive *` | README (7), GLOSSARY (1) |
| render-md | foreman (1) | decision-page (2) | - | README (2) |
| skill-check | - | - | - | README (1) |
| slots | dispatcher (4) | - | - | README (1), GLOSSARY (1) |
| start-foreman | dispatcher (10), foreman (3), observer (1) | feature, fix-bug, improve, incident, release (1 each) | `path-guard.sh` (comment) | README (4) |
| term-check | - | - | - | none |
| test | - | factory-retro-lens (1) | - | `.no-mistakes.yaml`, `.github/workflows/ci.yml`, README (3) |

### settings.json Bash rules that name bin/ commands

`claude-config/settings.json` (loaded by every session in the folder; permissions only):

- `ask`: `Bash(bin/project add *)`, `Bash(bin/project remove *)`, `Bash(bin/project exclusive *)`.
- `deny`: `Bash(bin/lavish share *)`, `Bash(npx *lavish-axi* share *)`, `Bash(bin/improve apply *)`.
- The git push rules in the same file (an `allow` for `git -C * push [-u] origin factory/*`, `ask` and `deny` lists) name no bin/ command.

`claude-config/factory-settings.json` (passed with `--settings` by `factory` and `start-foreman`): three hook commands `python3 -I "$CLAUDE_PROJECT_DIR/bin/observe-event" <PostToolUseFailure|PermissionDenied|SubagentStop>`, and a `Notification` hook (`permission_prompt`) that runs `notify-send` directly.

### What config-check checks that names bin/ commands

- `bin/factory-check` must exist and parse; its `EXPECTED` dict is read as source.
- The literal text `bin/assess close-suggestion` must appear in the gate text it examines (line 485 of `config-check`).
- Hook paths `$CLAUDE_PROJECT_DIR/<path>` in agent frontmatter and `factory-settings.json` must exist, which covers `bin/observe-event`; path-guard and dispatcher-guard mode names are cross-checked.
- `settings.json` must have no `hooks` and no default `agent`.
- `config-check-test.py` additionally asserts literal strings in `dispatcher.md` and `foreman.md` (`bin/new-job`, `bin/improve start`, `bin/start-foreman`, `bin/close-foreman`, `bin/jobs`, `bin/project resolve`), that the foreman does not run `bin/new-job`, and that the dispatcher has no `kill-window`.
- `term-check` scans `bin/` itself, so any new file under `bin/` is scanned for the avoided words.

### Hooks (out of scope for porting; their calls into bin/)

- `claude-config/hooks/path-guard.sh`: on a block pipes the payload to `bin/observe-event PathGuardBlock`; error text names `bin/foreman-state`, `bin/start-foreman`, `bin/new-job`, `bin/improve start`, `bin/factory`.
- `claude-config/hooks/push-guard.sh`: on a block pipes to `bin/observe-event PushGuardBlock` (skipped when `PUSH_GUARD_NO_LOG=1`).
- `claude-config/hooks/dispatcher-guard.sh`: reads `jobs/_dispatcher/session` (written by `bin/factory`); messages name `bin/factory`.
- Hook tests: `path-guard-test`, `push-guard-test`, `push-guard-ci-test.py`, `dispatcher-guard-test`.

## Other facts relevant to the map's open questions

- `.no-mistakes.yaml` holds `commands:` with `test: bash bin/test`. `ci.yml` runs `bash bin/test` on pull_request, push to main and workflow_dispatch (ubuntu-latest, 10 minute timeout) and has no Go setup.
- `install` is the only place that sets executable bits; it lists the commands by name.
- `CLAUDE.md` and `docs/agents/*.md` name no `bin/` command.
- Commands with no dedicated test: `install`, `render-md`, `term-check`, `test`; `lavish` only through `foreman-test`; `new-job` only for its `Opened` field; `project` mostly its `exclusive` part.
