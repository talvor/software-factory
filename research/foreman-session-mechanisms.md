# Research: Claude Code mechanisms to start, observe and resume a foreman session

Ticket: talvor/software-factory#43. Map: splitting the single **orchestrator** into a long-lived **dispatcher** session and per-job **foreman** sessions so several jobs run at once.

**Question.** Which Claude Code mechanisms can a dispatcher session use to start, observe and resume an independent agent session (a foreman) for one job?

This is a factual comparison. It makes no recommendation.

## Method and versions

- Claude Code **v2.1.337** (`claude --version`), Linux, tmux 3.8. Researched 2026-12-11.
- Primary sources: the Claude Code docs at code.claude.com (links per claim, list at the end), `claude --help`, `claude agents --help`, `claude logs --help`, `claude attach --help`, `bin/lavish --help` and `bin/lavish poll --help` (lavish-axi 0.1.100, the version `bin/lavish` pins).
- Local experiments (**[tested]** below) ran in a throwaway scratch folder with a probe agent (`.claude/agents/probe.md`) on Haiku, and a hook that wrote each hook's input fields (`session_id`, `agent_type`, `agent_id`, `permission_mode`, `source`) to a log. Nothing in the factory was run.
- Claims marked **[unverified]** are not confirmed by docs or by a test.

## Repo context

- `bin/factory` resolves the project, `cd`s to the factory root, exports `FACTORY_PROJECT`, and runs `exec claude --agent orchestrator --add-dir "$repo" "$@"`. Extra args (such as `-p "/fix-bug ..."`) pass through, so the same script starts an interactive or a `-p` orchestrator.
- `claude-config/agents/orchestrator.md` declares a **frontmatter** `PreToolUse` hook: `path-guard.sh factory orchestrator`. `bin/install` copies `claude-config/` into `.claude/`, so it is a *project* agent.
- `claude-config/hooks/path-guard.sh` in `factory` mode reads `agent_type` from the hook input. An empty `agent_type`, or `orchestrator`, is treated as the orchestrator. Any other value is left to that specialist's own hook.
- `bin/observe-event` (hooked from `settings.json` on `PostToolUseFailure`, `PermissionDenied`, `SubagentStop`) records `agent` = `agent_type` or, if that is missing, `"orchestrator"`, and `session` = `session_id`. It finds the job id by searching the tool input, last message and cwd for an existing `jobs/<id>`.
- `claude-config/skills/decision-page/SKILL.md` step 3: run `bin/lavish poll <page>` with `run_in_background: true`; "In a non-interactive (`-p`) session, run it in the foreground and re-run it if it times out." That line came in with the commit that added Lavish (`4aa8cd9`). The commit gives no reason for it.
- `bin/lavish` is a thin wrapper: `exec npx -y lavish-axi@0.1.100 "$@"` with telemetry off and `share` refused. Its `poll` "long-polls indefinitely", and lavish-axi's own help says: "A background poll is allowed only through a harness-native tracked background-job facility whose completion result is guaranteed to resume or notify the same agent ... If the poll gets killed or times out before feedback arrives, re-run it - feedback remains queued until delivery."

## Summary table

| Mechanism | Several at once? | Watch progress | Watch exit / completion | Hooks identify it? | Background `bin/lavish poll` wakes it? |
|---|---|---|---|---|---|
| `claude -p --agent <name>` | Yes, one OS process each. **[tested]** 2 concurrent | `--output-format stream-json --verbose` on stdout (`system/init`, assistant/user messages, `task_*` events, `result`); transcript JSONL | Process exit code (0 ok, non-zero on failure, 143 on SIGTERM); final `result` message | Yes: `session_id`, and `agent_type` = agent name on every event **[tested]** | Yes, within limits: the run stays open, and Claude takes another turn when the command ends **[tested]**. The command is stopped after 10 min by default (max 2 h, or longer via env) |
| Interactive `claude --agent <name>` (own terminal or tmux pane) | Yes, one process each **[tested]** in tmux | Transcript JSONL, hooks, `claude agents --json` (`status` busy/waiting/idle), `tmux capture-pane` | Does **not** exit when a turn ends; sits idle **[tested]**. `Stop` hook per turn; process exit (with tmux `remain-on-exit`, `#{pane_dead_status}`) **[tested]** | Yes: `session_id`, `agent_type` **[tested]** | Yes. No time limit on background commands in a local interactive session |
| `claude --bg --agent <name>` (background session / agent view) | Yes, each its own process under a supervisor | `claude agents --json` (`state`, `status`, `waitingFor`), `claude logs <id>` (raw terminal output), transcript, hooks | `state` = `working`/`blocked`/`done`/`failed`/`stopped` **[tested]**. No exit code is documented | Yes: `session_id` (full UUID; the short id is its first 8 characters), `agent_type` **[tested]** | Unverified. Background sessions run unattended, which the docs list as subject to the background-command time limit |
| `--session-id`, `--resume`, `--continue`, `--fork-session` | Choosing ids lets a caller run many and address each one. Two processes on one session id write one transcript | n/a (session addressing) | n/a | `session_id` equals the `--session-id` value **[tested]**; `SessionStart.source` = `resume` or `fork` | n/a |
| Agent SDK (TS/Python `query()`) | Yes, each `query()` drives a Claude Code subprocess (see notes) | Typed message stream (same shapes as stream-json); SDK hook callbacks; `listSessions`/`getSessionMessages` | Result message (`subtype`), thrown error, `AbortController` | Filesystem hooks load by default (`settingSources` default = all), and SDK callback hooks are available. `agent_type` with the `agent` option **[unverified]** | SDK sessions count as unattended, so the same time limit applies. Wake-up behaviour inside a `query()` was not tested **[unverified]** |

## 1. `claude -p --agent <name>` (non-interactive)

**Start.** `claude -p "<prompt>" --agent <name> [--session-id <uuid>] [--permission-mode ...] [--output-format stream-json --verbose]`. With `--agent`, the main thread takes that agent's system prompt, tool restrictions and model, and can still spawn subagents through `Agent(...)` in its `tools` ([sub-agents](https://code.claude.com/docs/en/sub-agents.md)). `-p` refuses `--bg` ([headless](https://code.claude.com/docs/en/headless.md)).

**Several at once.** Each run is its own process. **[tested]** Two `-p --agent probe` runs started together, each with its own `--session-id`. Both finished with exit 0 and wrote separate transcripts (`~/.claude/projects/<encoded-cwd>/<session-id>.jsonl`).

**Progress.**
- `--output-format stream-json --verbose` streams newline-delimited JSON. The first event is `system/init` (model, tools, MCP servers, plugins), unless `SessionStart`/`Setup` hook events come before it as `hook_started`/`hook_response`. After that come assistant/user messages, `system/api_retry`, and the `result` message ([headless: stream responses / read session metadata](https://code.claude.com/docs/en/headless.md)). Subagent messages carry `parent_tool_use_id`, and `--forward-subagent-text` adds their text. `--include-hook-events` adds all hook lifecycle events.
- **[tested]** Background commands show up as `system` events `background_tasks_changed`, `task_started`, `task_updated` and `task_notification`.
- Docs warn: "Find each `result` message by `type`, because a message such as a task notification can follow a result and start another turn." **[tested]** One run produced two `result` messages (see section 6).
- Transcript JSONL is also written. Its format "is internal to Claude Code and changes between versions" ([sessions](https://code.claude.com/docs/en/sessions.md#where-transcripts-are-stored)).

**Exit.** "Claude Code exits with code 0 on success and a non-zero code when the run fails". Failures inside the run (for example auth) are printed as the result on stdout. SIGTERM makes it exit with code 143, leaves the turn unfinished, kills running Bash process trees, and runs `SessionEnd` hooks. SIGINT or the SDK's `interrupt()` ends the turn cleanly instead. Resuming an ended (EndConversation) session with `-p` exits 1 ([headless](https://code.claude.com/docs/en/headless.md); [tools reference](https://code.claude.com/docs/en/tools-reference.md)). `--json-schema` gives a validated `structured_output` field. `--max-budget-usd` caps spend.

**Hooks.** Docs: `agent_type` is "Present when the session uses `--agent` or the hook fires inside a subagent. For subagents, the subagent's type takes precedence" ([hooks: common input fields](https://code.claude.com/docs/en/hooks)). **[tested]** Every event (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `Stop`, `SessionEnd`) carried `agent_type: "probe"`, `agent_id: null`, and `session_id` equal to the `--session-id` passed. `permission_mode` was `default`.

Trust caveats for `-p`:
- Hooks in `.claude/settings.json` (and `--settings`) **do** run in `-p` even in an untrusted folder ([headless](https://code.claude.com/docs/en/headless.md)). **[tested]**
- An `--agent`'s **frontmatter** hooks (like the orchestrator's path-guard) run under `-p` only if the folder holding the agent file has been trusted through the interactive trust dialog: "a `-p` session doesn't count as trusted" ([sub-agents](https://code.claude.com/docs/en/sub-agents.md)). **[tested]** A frontmatter `PreToolUse` hook fired in `-p` in a folder trusted earlier, and did **not** fire in an untrusted copy of the same folder. The run still succeeded (exit 0), so the hook was skipped silently.
- `--bare` skips settings hooks, plugin hooks and SDK hook callbacks, and turns off background tasks ([headless: bare mode](https://code.claude.com/docs/en/headless.md)).

**Permission modes available to `-p`.** `--permission-mode` choices: `acceptEdits`, `auto`, `bypassPermissions`, `manual` (alias of `default`), `dontAsk`, `plan` (`claude --help`).
- Since v2.1.302, a `-p` run with nothing setting a mode starts in Manual (`default`). There, "a call that needs approval is denied unless something approves it", such as an allow rule/`--allowedTools`, a `PermissionRequest` hook, or `--permission-prompt-tool` ([permission modes](https://code.claude.com/docs/en/permission-modes.md); [headless](https://code.claude.com/docs/en/headless.md)).
- `auto`: a classifier reviews actions. It needs a supported plan, provider and model.
- `dontAsk`: denies anything that would prompt.
- `acceptEdits`: file edits and common filesystem commands.
- `bypassPermissions`: must be enabled at launch, is refused under root/sudo and under `--restricted`, and an admin can disable it.
- `plan`: "keeps its blocks" in `-p`.
- `--permission-prompts none` denies anything that would wait on a permission host and removes `AskUserQuestion`. `permissions.denyInsteadOfPrompting` does the same persistently. Denials appear as `permission_denied` system messages and in `result.permission_denials` ([headless](https://code.claude.com/docs/en/headless.md)).

## 2. Interactive `claude --agent <name>`, including tmux or terminal panes

**Start.** `claude "<first prompt>" --agent <name> [--session-id <uuid>]` in any terminal. Claude Code itself has no option to open a tmux pane for a plain session: `--tmux` "Create[s] a tmux session for the worktree (requires --worktree)" (`claude --help`). A dispatcher can start one with tmux itself, for example `tmux new-session -d -s <job> "claude ..."`. **[tested]**

Things to know:
- Variadic flags such as `--allowedTools` swallow a prompt placed after them. **[tested]** The pane exited 1 with "Claude Code stopped before granting tools". Put the prompt first, or use `--allowedTools=...`.
- An interactive session in a folder that has never been trusted **blocks on the workspace trust dialog**. **[tested]** It waited there until keys were sent with `tmux send-keys`.
- The agent's `initialPrompt` frontmatter field is auto-submitted when the agent runs as the main session ([sub-agents](https://code.claude.com/docs/en/sub-agents.md)).

**Several at once.** One process per terminal or pane. Same-machine sessions are listed by `claude agents --json` with `kind: "interactive"`, `pid`, `sessionId`, `name`, `status` (`busy`/`waiting`/`idle`) and, when waiting, `waitingFor` (`permission prompt`, `input needed`, ...) ([agent view](https://code.claude.com/docs/en/agent-view.md)). **[tested]** The tmux session appeared with `status: "idle"` after its turn.

**Progress.**
- Hooks fire as usual, with `transcript_path` in their input.
- `tmux capture-pane -p` shows the screen **[tested]**. This is rendered TUI text, not structured data.
- Cross-session messaging gives a structured channel between live local sessions (section 7).

**Exit.** An interactive session does **not** exit when its turn ends; it waits at the prompt. **[tested]** A follow-up prompt typed in with `tmux send-keys` ran as a second turn. `/exit` ended the process. With tmux `remain-on-exit on`, `#{pane_dead}`/`#{pane_dead_status}` gave `1`/`0`. The `Stop` hook marks the end of each turn, and `SessionEnd` fires at exit. **[tested]**

**Hooks.** **[tested]** `agent_type: "probe"`, `session_id` = the `--session-id` value, on all events. `permission_mode` was `auto` here (the interactive default followed this machine's settings, unlike `-p`'s Manual default).

**Background `bin/lavish poll`.** The decision-page skill already uses it this way. Docs: "A local session you work in from a terminal ... has no time limit on background commands", and a command the main conversation started "keeps running after a final response, until it exits, is stopped, or reaches its time limit" ([tools reference: background commands](https://code.claude.com/docs/en/tools-reference.md)). Its completion notifies Claude, which takes a new turn.

## 3. `claude --bg` background sessions (agent view)

Not named in the ticket, but `claude --help` lists it as a built-in way to start, observe and resume independent sessions.

**Start.** `claude --agent <name> --bg "<prompt>"` (optionally `--name`). It prints a short id, and `claude --bg` with `-p` is rejected ([agent view](https://code.claude.com/docs/en/agent-view.md)). A supervisor service hosts each session as its own Claude Code process. **[tested]** `backgrounded · 0f39ae10 · probe-bg`.

Things to know:
- Since v2.1.281, `--bg` checks workspace trust first. Where no dialog can show (a script), it exits with `Workspace not trusted`.
- An unknown `--agent` name fails the launch.
- Before editing, a background session moves itself into a git worktree under `.claude/worktrees/` unless `worktree.bgIsolation` is `"none"`. Since v2.1.198, a session that isolated itself in a worktree "commits, pushes its own isolated branch ... and opens a draft pull request when it finishes instead of asking first".
- Whether `--session-id` combines with `--bg` is **[unverified]**.

**Several at once.** Yes. Each consumes quota separately, and agent view is a research preview ([agent view: limitations](https://code.claude.com/docs/en/agent-view.md)). Idle sessions have their process stopped after about an hour unattached; the conversation stays on disk.

**Progress and exit.**
- `claude agents --json [--all]` is "the supported way to read session state from outside Claude Code, for example from ... another Claude session that supervises background work". Fields: `id`, `sessionId`, `name`, `state` (`working`/`blocked`/`done`/`failed`/`stopped`), `status`, `waitingFor`, `pid`, `cwd`, `startedAt`.
- `claude logs <id>` prints recent raw terminal output (ANSI escapes included) **[tested]**. `claude attach/stop/rm/respawn <id>` manage the session.
- Files under `~/.claude/jobs/<id>/` "are not a stable interface".
- The `Notification` hook fires with `agent_needs_input`/`agent_completed` while agent view is open.
- No numeric exit code is documented.
- **[tested]** After its turn the session showed `state: "done"`, `status: "idle"`.

**Resume and follow-up.** `claude --resume <session-id> --bg "<prompt>"` continues it in the background under the same id. Interactive `claude --resume <id>` on a running background session attaches to it. Adding `-p` with output or config flags exits 1 instead and tells you to use `claude attach` ([sessions](https://code.claude.com/docs/en/sessions.md#resume-a-running-background-session)).

**Hooks.** **[tested]** `session_id` = full UUID beginning with the short id, `agent_type: "probe"`, `permission_mode: "auto"`.

**Background `bin/lavish poll`.** **[unverified]** The tools reference applies the background-command time limit (30 min default, 2 h max) to "a session that runs unattended, such as a run with the `-p` flag, an Agent SDK application, a CI job, or a cloud session". It does not name agent-view background sessions on either list.

## 4. `--session-id`, `--resume`, `--continue`, `--fork-session`

- `--session-id <uuid>` sets the conversation id, which must be a valid UUID (`claude --help`). **[tested]** The hook `session_id`, the stream-json `session_id`, and the transcript file name all matched the given UUID.
- `--resume <id|name|transcript-path>` resumes a specific session from any directory. The lookup checks the current project and its worktrees first, then every other project on the machine ([sessions](https://code.claude.com/docs/en/sessions.md)). **[tested]** `claude -p --resume <B>` recalled the earlier run's output and exited 0.
- On resume, `SessionStart` fires with `source: "resume"` (`"fork"` with `--fork-session`) ([hooks](https://code.claude.com/docs/en/hooks)). **[tested]** `SessionStart` on resume had `agent_type: null`, but later events of the resumed run (no `--agent` passed) had `agent_type: "probe"`. The docs say a resumed or restarted *backgrounded* `--agent` session restores the agent's system prompt and tool restrictions ([agent view, v2.1.216](https://code.claude.com/docs/en/agent-view.md)). Whether a plain `-p --resume` without `--agent` restores the agent's prompt and tools, beyond the hook field, is **[unverified]**.
- `--continue` reopens the most recent session in the current directory. `-p` and SDK sessions are left out of the picker and out of interactive `--continue`, but `claude -p --continue` includes them. `--continue` never opens a background session that is still running.
- `-p --resume` starts in the mode a new `-p` run would (Manual unless set), except for the plan-mode rules. Flags such as `--add-dir`, `--settings`, `--mcp-config` and `--allowedTools` must be passed again ([sessions: flags to pass again](https://code.claude.com/docs/en/sessions.md)). This matters for `bin/factory`'s `--add-dir "$repo"`.
- Concurrency: "If you resume the same session in two terminals or two `claude -p` runs at the same time, both write to one transcript. When you resume that session later, messages from one of them can be missing." `--fork-session` gives each run its own id.
- A resumed session does not restore background Bash or Monitor tasks. Background work that ended with the earlier process appears as a note that it didn't finish. `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1` continues an interrupted turn on resume ([sessions](https://code.claude.com/docs/en/sessions.md); [headless](https://code.claude.com/docs/en/headless.md)).

## 5. Agent SDK (TypeScript / Python)

- `query()` options include `agent` (main-thread agent name, defined in `agents` or settings), `agents`, `sessionId`, `resume`, `continue`, `forkSession`, `permissionMode`, `canUseTool`, `settingSources` (default "CLI defaults (all sources)"; `[]` disables user/project/local settings), `hooks` (callbacks), `cwd`, `additionalDirectories` (passed as `--add-dir`), `persistSession`, `abortController` ([TypeScript reference](https://code.claude.com/docs/en/agent-sdk/typescript.md)).
- The SDK bundles a native Claude Code binary and runs it as a subprocess. The reference describes `startup()` as pre-warming "the CLI subprocess" and documents `spawnClaudeCodeProcess`. That each `query()` gets its own process is inferred, not stated **[unverified]**.
- The session id is on every result message and on the init system message. Resume and fork work as in the CLI. `listSessions()`/`getSessionMessages()` and `getSessionInfo`/`renameSession`/`tagSession` enumerate and label sessions. Sessions are stored at the same `~/.claude/projects/...` path ([SDK sessions](https://code.claude.com/docs/en/agent-sdk/sessions.md)).
- Permissions: with no mode set, an SDK session starts in Manual, and `canUseTool` is called only when the flow would prompt ([permission modes](https://code.claude.com/docs/en/permission-modes.md)).
- Progress: the same message types as stream-json. Exit: the result message, or `query()` throws after an error result.
- Hooks: filesystem hooks load through `settingSources`. Programmatic hook callbacks exist. Running several `query()` calls at once in one host process is not documented on the pages read **[unverified]**.
- The repo has no SDK dependency. Using the SDK would add a Node or Python host program; the factory is currently shell scripts plus Claude Code config.

## 6. Does a background `bin/lavish poll` wake a `-p` session?

**Yes, by docs and by test, within a time limit.** This contradicts the decision-page skill's premise for current Claude Code.

- Docs ([headless: background tasks at exit](https://code.claude.com/docs/en/headless.md)): "After Claude finishes its turn and stdin has closed, a `claude -p` run can stay open to wait for background work that Claude started ... for a command that the main conversation started ... the run waits until the command exits or reaches its time limit. Claude then takes one more turn with the outcome. While the command runs, the 10-minute cap doesn't end the wait."
- **[tested]** A `-p --output-format stream-json` run started `sleep 20; echo BG_FINISHED` with `run_in_background: true`. It ended its turn (`result` "STARTED") and stayed open. It then emitted `task_notification`, read the output file, and produced a **second** `result` ("BG_FINISHED") before exiting 0.

Limits that apply to a `-p` run ([tools reference: time limit for background commands](https://code.claude.com/docs/en/tools-reference.md)):
- In a `-p` run whose prompt is passed as text, a background command gets **10 minutes** by default, or the `timeout` Claude passes, up to **2 hours**. Then it is stopped, and Claude is told "Background command ... was stopped after reaching its background time limit" and can start it again.
- `BASH_DEFAULT_TIMEOUT_MS` (above 600000 for text-prompt `-p`) raises the default. `BASH_MAX_TIMEOUT_MS` (above 7200000) raises the maximum.
- With `--input-format stream-json`, the defaults are 30 minutes.
- A **foreground** Bash command is capped at 2 min by default and 10 min maximum (`BASH_MAX_TIMEOUT_MS`). At its timeout it **moves to the background** instead of being stopped, unless it starts with `sleep`. The background limit then counts from the move. So a "foreground" poll in `-p` also turns into a background task after 10 minutes at most.
- **Monitor** watches end after 5 min by default and at most 10 min in a single-prompt `-p` run, so they suit a long developer wait less well.
- If a program drives `-p` with `--input-format stream-json` and closes stdin and stdout, background commands can be stopped ("Nothing reads the output any more"). `--max-budget-usd` also stops background work when the cap is reached.
- `--bare` turns off background tasks entirely.

Why the skill may say "foreground": **[unverified]** The skill line was written with the Lavish integration (commit `4aa8cd9`) and gives no reason. lavish-axi's own help allows a background poll "only through a harness-native tracked background-job facility whose completion result is guaranteed to resume or notify the same agent". The docs above describe Claude Code's `run_in_background` as such a facility in `-p`. The skill may predate the `-p` wait-at-exit behaviour; its version history was not found, beyond a v2.1.295 note that turn printing changed.

The same limits apply to an Agent SDK host (an unattended session).

## 7. Other session-to-session channels (context)

- **Cross-session messaging** (`ListAgents`, `SendMessage`; v2.1.224+). Same-machine sessions, interactive, background and **`-p`**, bind an inbox socket and can message each other. `--bare` sessions bind none.
- A message arriving at an idle session starts a new turn. During a turn it is read between tool calls.
- `SendMessage` with `notify_when_idle` asks a local session for one notice when it next goes idle or exits. Only the main conversation can subscribe, and the subscription lasts up to 12 h.
- Inbound control is `crossSessionInbound` (`accept`/`hold`/`refuse`). By default, messages are held when exactly one side bypasses permissions. A `-p` session cannot show the approval dialog, so held messages expire after `dialogExpiry` (5 min). The docs suggest `--settings '{"crossSessionInbound":"accept"}'` for unattended `-p` workers.
- A message never counts as consent, so it cannot answer a permission prompt.
- Hooks and Bash commands get `CLAUDE_CODE_MESSAGING_SOCKET` and `CLAUDE_CODE_MESSAGING_TOKEN` to post into their own session.
- Source: [cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging.md). Not tested here.

## Facts that bear on the existing factory code

- `observe-event` and `path-guard.sh` treat a missing `agent_type` as the orchestrator. Every session started with `--agent X` reports `agent_type: "X"` **[tested]**, so a foreman started as `--agent <foreman-name>` would show up under that name, not as `orchestrator`.
- `session_id` is unique per session, so it can tell concurrent sessions apart in `metrics/events.jsonl`.
- **[tested]** In a resumed run, `SessionStart` had `agent_type: null`.
- The orchestrator's path-guard is a project-agent frontmatter hook. It is skipped silently in `-p` unless the factory folder was trusted interactively **[tested in a scratch folder]**.
- Concurrent sessions started from the same cwd (the factory root, as `bin/factory` does) share one `~/.claude/projects/<encoded-cwd>/` folder but have separate `<session-id>.jsonl` files **[tested]**.

## Sources

- CLI help: `claude --help`, `claude agents --help`, `claude logs --help`, `claude attach --help` (v2.1.337, run locally)
- Run Claude Code programmatically (headless / `-p`): https://code.claude.com/docs/en/headless.md
- Hooks reference (common input fields, SessionStart sources): https://code.claude.com/docs/en/hooks
- Manage sessions (resume, continue, fork, transcripts): https://code.claude.com/docs/en/sessions.md
- Tools reference (background commands, time limits, Monitor, EndConversation): https://code.claude.com/docs/en/tools-reference.md
- Permission modes: https://code.claude.com/docs/en/permission-modes.md
- Agent view / background sessions: https://code.claude.com/docs/en/agent-view.md
- Subagents (`--agent`, frontmatter hooks, trust under `-p`): https://code.claude.com/docs/en/sub-agents.md
- Cross-session messaging: https://code.claude.com/docs/en/cross-session-messaging.md
- Agent SDK sessions: https://code.claude.com/docs/en/agent-sdk/sessions.md
- Agent SDK TypeScript reference (Options): https://code.claude.com/docs/en/agent-sdk/typescript.md
- tmux 3.8 man page (`remain-on-exit`, `pane_dead_status`, `capture-pane`, `send-keys`)
- lavish-axi 0.1.100: `bin/lavish --help`, `bin/lavish poll --help`
- Repo: `bin/factory`, `bin/lavish`, `bin/observe-event`, `bin/install`, `claude-config/hooks/path-guard.sh`, `claude-config/agents/orchestrator.md`, `claude-config/skills/decision-page/SKILL.md`, `claude-config/settings.json`
