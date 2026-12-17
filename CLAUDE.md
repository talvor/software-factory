# Software Factory

The factory's house rules live in the `factory-rules` skill (`claude-config/skills/factory-rules/SKILL.md`), which every factory agent loads; a plain session in this folder doesn't.

## Agent skills

### Issue tracker

The repo and its pull requests live on Bitbucket Cloud (`talvor/software-factory`, private). Bitbucket Cloud has no issue tracker, so issues and specs stay in GitHub Issues on the earlier GitHub repo (`talvor/software-factory`, public). Agents don't file or change issues unless the developer asks. See `docs/agents/issue-tracker.md`.

### Triage labels

Default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. See `docs/agents/domain.md`.
