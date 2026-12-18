# Software Factory

A system of agents that takes a request for a software change, works on it in a copy of a project, and stops for a developer's decision before anything is merged, released or deployed.

## Language

### People and places

**Developer**:
The person who runs the factory, answers its questions and decides at its stops.
_Avoid_: human, user, owner

**Factory**:
The system of agents and their instructions that runs from the install directory, with the records of how jobs went.
_Avoid_: the repo

**Source repository**:
The main checkout of the git repository the factory is developed and installed from. `bin/install` copies its code into the install directory, and `/improve` proposes changes to it.
_Avoid_: the repo, checkout

**Install directory**:
Where the factory runs and keeps its state: `$XDG_DATA_HOME/ai-factory`, or `~/.local/share/ai-factory` when that is unset or empty. It holds the installed code and the state (`projects.tsv`, `jobs/`, `worktrees/`, `metrics/`).
_Avoid_: the factory folder

**Project**:
A git repository registered with the factory, meaning its main checkout, which the factory never changes directly.
_Avoid_: target repo, repo

**Exclusive project**:
A project the developer has marked `exclusive` with `bin/project` (off by default) because its jobs can't share something, such as a fixed dev-server port or a local database. It has at most one running foreman: a second job on it is opened and queued until the first foreman finishes.
_Avoid_: locked project, single-job project

**Worktree**:
A job's own checkout of its project, where all of the job's work happens.
_Avoid_: target repo, checkout, working copy

### Work

**Job**:
One run of work for one request on one project.
_Avoid_: ticket, run, workflow

**Queued** (a job status):
A job that is open and has its request written but whose foreman has not started, because three foremen are already unfinished (the one limit, set in `bin/slots`) or its project is an exclusive project with a foreman running. The dispatcher starts queued jobs oldest first when a slot frees, and `bin/jobs` shows them under running, marked "queued". A foreman counts against the limit until it sets `finished`.
_Avoid_: pending, waiting (a job *waits* on a decision page)

**Task**:
One ordered item in a job's plan.
_Avoid_: ticket, step, job (for a single item)

**Job type**:
The kind of a job: feature, bug, release, incident or improvement.
_Avoid_: workflow type, mode

**Pipeline**:
The fixed sequence of stages that a job type follows.
_Avoid_: workflow, process

**Stage**:
One step of a pipeline, owned by one or more specialists. A job's Log also records stages that are not pipeline steps: `intake`, the dispatcher opening the job; `instruction`; `recovery`, the first stage logged by a foreman that replaces or resumes one that stopped; `handover`, the dispatcher taking `job.md` over once the foreman has finished; and `cleanup`.
_Avoid_: phase, step

**Gate**:
A planned point where a job stops until the developer decides.
_Avoid_: checkpoint, handoff

**Escalation**:
An unplanned stop where the factory couldn't resolve something itself, for example after two failed fix rounds. It ends at the developer, like a gate.
_Avoid_: failure, blocker

**Improvement**:
A job on the factory itself, with no project, that proposes changes to the factory's instructions. It is the fifth job type.
_Avoid_: self-improvement, upgrade

**Proposal**:
The output of an improvement: a set of changes to the instructions that only the developer can apply.
_Avoid_: patch, change request

### Agents

**Agent**:
Any agent defined by the factory.
_Avoid_: bot, subagent

**Dispatcher**:
The agent the developer talks to, started by `bin/factory` in the tmux session `factory`. It opens jobs and starts their foremen, shows the index of open jobs, passes the developer's instructions on, and closes jobs out after their gate. It never runs a pipeline stage.
_Avoid_: orchestrator, manager, main agent

**Orchestrator**:
Retired. The single agent that once opened and ran every job; its work is now split between the dispatcher and the foremen. The word stays only in records of jobs run before it was retired, and is no alias for either.

**pr-shepherd**:
The specialist that pushes a feature or bug job's branch, opens its PR and keeps its CI checks green before the gate. The only agent that pushes.
_Avoid_: pusher, CI bot

**Foreman**:
The agent that runs one job's pipeline in its own Claude session and directs that job's specialists. It is tied to one job, and so to at most one project.
_Avoid_: job runner, worker

**Specialist**:
Any agent other than the dispatcher or a foreman, each owning one stage of the work.
_Avoid_: subagent, worker

### Assessment

**Assessment**:
Everything the factory records about how one job went, made of checks, an evaluation and observations.
_Avoid_: review, audit, scorecard

**Check**:
A mechanical test of a job, made by a script rather than by judgement.
_Avoid_: validation, lint

**Test step**:
One named part of the factory's own test run (`bin/test`), such as one test file or the syntax check, that passes, fails or skips on its own. Not a **Stage** or a **Task**.
_Avoid_: bare "step" for it

**Evaluation**:
The evaluator's grades for the agents that worked on a job.
_Avoid_: review, assessment (the umbrella term)

**Grade**:
A score from 1 to 5 given to one agent's output in an evaluation.
_Avoid_: score, rating

**Observation**:
The observer's point about how a job's process went, traced to the instruction that allowed it.
_Avoid_: finding

### Review and approval

**Review**:
A reviewer agent's examination of a diff.
_Avoid_: using it for the developer's decision, or for a job's status

**Finding**:
One point from a review, with a severity of blocking, should-fix or nit.
_Avoid_: observation, issue, comment

**CI check**:
A check that a project's CI runs on a pull request's head commit. Not a factory **Check**.
_Avoid_: bare "check" for it

**Approval**:
The developer's decision at a gate. The developer approves or answers; agents review.
_Avoid_: sign-off, review

**Decision page**:
A page shown to the developer that holds a question to answer or a document to approve.
_Avoid_: review page, Lavish page

### Instructions

**Instructions**:
Everything that tells agents what to do: agent definitions, skills and house rules.
_Avoid_: prompt, system prompt

**House rules**:
The factory's always-loaded rules, which every agent inherits.
_Avoid_: global prompt, config

**Guardrails**:
The house rules that always apply, even over a project's own rules.
_Avoid_: safety rules, policies

**Skill**:
A packaged set of instructions loaded on demand. Some start a workflow, some are reference material.
_Avoid_: command, slash command

**Vendored skill**:
An adapted copy of a third-party skill, kept in the factory so it only changes when the developer changes it.
_Avoid_: plugin skill, imported skill

### Severity

**Blocking**:
Must be resolved before the job can continue, whether it is a review point that stops a merge or a question that stops the build.
_Avoid_: critical, must-fix
