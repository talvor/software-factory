---
name: decision-page
description: Present a question the developer must answer, or a document the developer must approve, as a decision page in Lavish and wait for the response. Use for every blocking question, escalation, disagreement and approval gate in a factory job.
---

# Decision pages with Lavish

Only the agent that talks to the developer does this: a job's foreman, or the orchestrator. Run every command as `bin/lavish` from the factory root, never `npx lavish-axi` directly. Where Lavish output suggests a `lavish-axi ...` command, run it as `bin/lavish ...`.

## 1. Get current guidance

Once per session, run `bin/lavish --help`. Before writing a page, run `bin/lavish playbook <id>` for each that applies (`bin/lavish playbook` lists them). `input` is required for any page that collects an answer or a verdict.

## 2. Write the page

Save it as `jobs/<job-id>/review/<NN>-<topic>.html`. If there is no job yet, use `jobs/_intake/<topic>.html`. Batch everything that is open now into one page.

- **Questions:** number them (**Q1**, **Q2**, ...) and give each a recommended answer. Word each question so that "yes" accepts your recommendation. Say why each is being asked, what each option means and what happens next, and always allow a free-text answer. Ask every question that is open now in one round; a question that depends on another open one waits for the next round.

  ```
  ❓ **Q1** - **<title>**: <question, with the options if any>

  ➡️ <your recommended answer>
  ```
- **Merge gates (feature and bug jobs):** the page opens with the job's `summary.md` (summary as a diagram or tree, before and after evidence, merge danger), rendered from the file with `<!-- md ../summary.md -->`, then the PR URL (or "no PR: <reason>"), the CI verdict and final CI check results, any commits pr-shepherd added, the re-review verdicts of those commits, the test results, review verdicts and open items, then the verdict control.
- **Documents:** show the full content faithfully, not just your summary. Link claims to file paths and lines. Put open findings and risks at the top.
- **Markdown files:** never paste or retype markdown into the page. Where each document goes, write `<!-- md <path relative to the page> -->` and `<!-- /md -->` on their own lines (for example `<!-- md ../spec.md -->`), then run `bin/render-md <page.html>`. It fills the block with the document as formatted HTML. Don't wrap the block in `<pre>`. Run it again whenever the document changes.
- **Gates:** end with an explicit verdict control, such as *Approve* or *Request changes*, plus a comment box.
- Never put secrets or the contents of secret files in a page.

## 3. Open it and wait

1. `bin/lavish <page.html>`
2. Tell the developer in one or two lines what is waiting for them.
3. `bin/lavish poll <page.html>` with the Bash tool's `run_in_background: true`, so you are notified when feedback arrives. A foreman always runs in an interactive session, so this applies to it as written. For the orchestrator only: in a non-interactive (`-p`) session, run it in the foreground and re-run it if it times out.

## 4. Act on the response

- Record each answer or verdict under **Decisions by the developer** in `job.md`.
- If the developer asks for changes, have the owning agent make them, update the page, and reply and wait again with `bin/lavish poll <page.html> --agent-reply "..."`.
- When no further feedback is needed, close the loop with `bin/lavish reply <page.html> --agent-reply "..."`.
- Silence, a closed or disconnected window, or an ended session without an answer is **not** approval. Don't reopen an ended session uninvited. Stop and say what is still open.
- Approving a page never lifts a guardrail: you still don't merge or deploy, and neither the foreman nor the orchestrator ever pushes. Only pr-shepherd's PR and CI stage pushes, and the guardrails limit it.

## If Lavish doesn't work

If `bin/render-md` fails, tell the developer the error and give the document's path on the page instead of pasting its text.

If `bin/lavish` fails, tell the developer the error, then ask the question in the terminal or give the document's path. Don't skip the question or the approval.
