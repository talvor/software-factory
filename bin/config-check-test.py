#!/usr/bin/env python3
# bin/test: source-only (needs claude-config/)
"""Test bin/config-check against the pr-shepherd rules, on throwaway copies of the factory's instructions.
usage: config-check-test.py        exit 1 if any case fails

Shows that the pr-shepherd agent is a real, listed agent, that only pr-shepherd (and nobody else) is allowed
to push, and that breaking any part of that rule makes config-check fail. It also shows that every agent
loads the factory-rules skill and that settings.json stays plain (no default agent, no hooks), so a plain
session in the factory folder is an ordinary one, that the foreman holds the specialist roster and push rules,
and that the dispatcher has no Agent tool, runs its hooks and never pushes. Each case copies bin/, claude-config/
and CLAUDE.md into a temporary root, changes one thing, runs the copy and checks the
exit status and the FAIL kinds it prints. A few cases read the real repo's text for literals the rules name
(the guardrail in the factory-rules skill, the verdict lines, the glossary term). Writes only to a temporary directory."""
import ast, json, os, re, shutil, subprocess, sys, tempfile

root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
AGENT = os.path.join("claude-config", "agents", "pr-shepherd.md")
DISPATCHER = os.path.join("claude-config", "agents", "dispatcher.md")
FOREMAN = os.path.join("claude-config", "agents", "foreman.md")
IMPL = os.path.join("claude-config", "agents", "implementer.md")
SETTINGS = os.path.join("claude-config", "settings.json")
FACTORY_SETTINGS = os.path.join("claude-config", "factory-settings.json")
RULES = os.path.join("claude-config", "skills", "factory-rules", "SKILL.md")
failed = 0


def report(ok, name, detail=""):
    global failed
    failed += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" ({detail})"))


def read_repo(rel):
    with open(os.path.join(root, rel), encoding="utf-8") as handle:
        return handle.read()


def make_copy(tmp):
    os.makedirs(os.path.join(tmp, "bin"))
    for script in os.listdir(os.path.join(root, "bin")):  # hooks in settings.json run scripts from bin/
        source = os.path.join(root, "bin", script)
        if os.path.isfile(source):
            shutil.copy(source, os.path.join(tmp, "bin", script))
    shutil.copytree(os.path.join(root, "claude-config"), os.path.join(tmp, "claude-config"))
    shutil.copy(os.path.join(root, "CLAUDE.md"), os.path.join(tmp, "CLAUDE.md"))


def edit(tmp, rel, func):
    path = os.path.join(tmp, rel)
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(func(text))


def run_check(tmp):
    done = subprocess.run([sys.executable, "-I", "-B", os.path.join(tmp, "bin", "config-check")],
                          capture_output=True, text=True)
    fails = re.findall(r"^FAIL (\S+?)(?::[\w.\[\]]+)?: ([\w-]+): (.*)$", done.stdout, re.M)
    return done.returncode, done.stdout, fails


def scenario(name, mutate, kinds=None, where=None, mention=None):
    """kinds: the exact set of FAIL kinds expected; None means the copy must pass. where: a path every
    expected FAIL line should sit in (substring); mention: text that must appear in some FAIL line."""
    with tempfile.TemporaryDirectory() as tmp:
        make_copy(tmp)
        if mutate:
            try:
                mutate(tmp)
            except OSError as error:
                report(False, name, f"cannot set up the case: {error}")
                return
        code, out, fails = run_check(tmp)
        if kinds is None:
            report(code == 0 and out.startswith("OK"), name, f"exit {code}: {out.strip()[:300]}")
            return
        got = {kind for _, kind, _ in fails}
        ok = code != 0 and got == set(kinds)
        if ok and where:
            ok = any(where in path for path, kind, _ in fails)
        if ok and mention:
            ok = mention in out
        report(ok, name, f"exit {code}, kinds {sorted(got)}, want {sorted(kinds)}: {out.strip()[:300]}")


def strip_word(word_re):
    """Replace a word in the instruction text, leaving the frontmatter (and its push-guard hook) alone."""
    def go(text):
        front = re.match(r"---\n.*?\n---\n", text, re.S)
        cut = front.end() if front else 0
        return text[:cut] + re.sub(word_re, "sync", text[cut:], flags=re.I)
    return go


def edit_json(tmp, change, rel=SETTINGS):
    def go(text):
        data = json.loads(text)
        change(data)
        return json.dumps(data, indent=2)
    edit(tmp, rel, go)


def drop_push_guard(rel):
    """Remove the push-guard PreToolUse entry (matcher line through its command line) from an agent's frontmatter."""
    def go(text):
        new = re.sub(r"\n[ \t]*- matcher: \"?Bash\"?\n[ \t]*hooks:\n[ \t]*- type: command\n[ \t]*command: [^\n]*push-guard\.sh[^\n]*",
                     "", text, count=1)
        if new == text:
            raise OSError(f"no push-guard hook found in {rel}")
        return new
    return lambda tmp: edit(tmp, rel, go)


def drop_factory_rules(rel):
    def go(text):
        new = re.sub(r"\n[ \t]*- factory-rules[ \t]*(?=\n)", "", text, count=1)
        if new == text:
            raise OSError(f"factory-rules not listed in {rel}")
        return new
    return lambda tmp: edit(tmp, rel, go)


def frontmatter_fields(text):
    block = text.split("---")[1] if text.startswith("---") else ""
    return dict(re.findall(r"^([A-Za-z][\w-]*):[ \t]*(.*)$", block, re.M))


# --- criteria 1, 31, 32: the finished repo passes, and pr-shepherd is a real agent
scenario("32 baseline: roster, references, push rule and expected files pass on a copy", None)

try:
    agent_text = read_repo(AGENT)
except OSError:
    agent_text = None
report(agent_text is not None, "1 agent file claude-config/agents/pr-shepherd.md exists")
if agent_text is not None:
    fields = frontmatter_fields(agent_text)
    report(fields.get("name", "").strip("'\"") == "pr-shepherd", "1 name matches the file name")
    for key in ("description", "tools", "model"):
        report(bool(fields.get(key, "").strip()), f"1 frontmatter has a {key} field")
    tools = [t.strip().split("(")[0] for t in fields.get("tools", "").split(",")]
    report("Bash" in tools and {"Write", "Edit"} <= set(tools), "2 has write tools and Bash")
    report("path-guard.sh" in agent_text and re.search(r"path-guard\.sh\"?\s+no-tests\s+pr-shepherd", agent_text) is not None,
           "3 write calls go through the no-tests hook mode with its own name")
    for verdict in ("CI: GREEN", "CI: NO CI", "CI: PENDING", "CI: ESCALATED", "NO PR:"):
        report(verdict in agent_text, f"22 verdict line '{verdict}' is named in the agent")
    report(re.search(r"\b3[\s-]*min(?:ute)?s?\b", agent_text) is not None and re.search(r"\b20[\s-]*min(?:ute)?s?\b", agent_text) is not None,
           "14/15 the 3 and 20 minute limits are written as numbers")
    report("ci.md" in agent_text, "22 the output file ci.md is named in the agent")
else:
    for key in ("name matches", "frontmatter fields", "write tools", "hook mode", "verdict lines", "limits", "ci.md"):
        report(False, f"1/2/3/14/15/22 {key}", "agent file missing")

# --- criterion 1: roster
def drop_from_roster(tmp):
    def go(text):
        new = re.sub(r"(Agent\([^)]*?)\s*,\s*pr-shepherd\b|(Agent\()pr-shepherd\s*,\s*", lambda m: (m.group(1) or m.group(2)), text, count=1)
        if new == text:
            raise OSError("pr-shepherd not found in the Agent(...) roster")
        return new
    edit(tmp, FOREMAN, go)


scenario("1 roster-unlisted: pr-shepherd missing from the foreman's Agent(...) list", drop_from_roster,
         kinds={"roster-unlisted"}, mention="pr-shepherd")
scenario("1/32 roster-no-file and ref-agent: pr-shepherd listed and referenced but its file is gone",
         lambda tmp: os.remove(os.path.join(tmp, AGENT)),
         kinds={"roster-no-file", "ref-agent"}, mention="pr-shepherd")

# --- criterion 2: classification
def drop_write_tools(tmp):
    def go(text):
        def tools_line(m):
            kept = [t.strip() for t in m.group(1).split(",") if t.strip() not in ("Write", "Edit", "MultiEdit", "NotebookEdit")]
            return "tools: " + ", ".join(kept)
        return re.sub(r"^tools:[ \t]*(.*)$", tools_line, text, count=1, flags=re.M)
    edit(tmp, AGENT, go)


scenario("2 unclassified: pr-shepherd without write tools is not silently accepted", drop_write_tools,
         kinds={"unclassified"}, where="pr-shepherd")

# --- criteria 5, 10, 30, 31, 32: push rule
scenario("5/31 push-rule: the dispatcher's push text removed", lambda tmp: edit(tmp, DISPATCHER, strip_word(r"\bpush\w*")),
         kinds={"push-rule"}, where="dispatcher")
scenario("31/32 push-rule: push text removed from pr-shepherd", lambda tmp: edit(tmp, AGENT, strip_word(r"\bpush\w*")),
         kinds={"push-rule"}, where="pr-shepherd")
for phrase in ("never force-push", "gh pr merge", "factory/<job-id>"):
    scenario(f"31 push-rule: pr-shepherd without '{phrase}'",
             lambda tmp, p=phrase: edit(tmp, AGENT, lambda t: t.replace(p, "REDACTED")),
             kinds={"push-rule"}, where="pr-shepherd", mention=phrase)
scenario("31 push-rule: pr-shepherd no longer says it never pushes main or master",
         lambda tmp: edit(tmp, AGENT, strip_word(r"\b(?:main|master)\b")),
         kinds={"push-rule"}, where="pr-shepherd")
scenario("31 push-rule: another agent with Bash that no longer says it never pushes",
         lambda tmp: edit(tmp, IMPL, strip_word(r"\bpush\w*")), kinds={"push-rule"}, where="implementer")

scenario("10 push-ask: Bash(git push *) removed from the ask list",
         lambda tmp: edit_json(tmp, lambda d: d["permissions"]["ask"].remove("Bash(git push *)")), kinds={"push-ask"})
scenario("10 push-deny: a deny rule removed",
         lambda tmp: edit_json(tmp, lambda d: d["permissions"]["deny"].remove("Bash(git push * main)")), kinds={"push-deny"})
scenario("10 push-allow: a broader push allow rule added",
         lambda tmp: edit_json(tmp, lambda d: d["permissions"].setdefault("allow", []).append("Bash(git push *)")),
         kinds={"push-allow"})
C_PUSH_ALLOW = ["Bash(git -C * push -u origin factory/*)", "Bash(git -C * push origin factory/*)"]
C_PUSH_ASK = "Bash(git -C * push *)"


def allow_c_push(extra=()):
    def change(d):
        d["permissions"]["ask"] = [r for r in d["permissions"]["ask"] if r != C_PUSH_ASK]
        d["permissions"].setdefault("allow", []).extend(list(C_PUSH_ALLOW) + list(extra))
    return lambda tmp: edit_json(tmp, change)


scenario("72 push-allow: the two git -C factory/* push allow rules are accepted", allow_c_push())
scenario("72 push-allow: only the -u -C push allow rule is accepted too",
         lambda tmp: edit_json(tmp, lambda d: d["permissions"].setdefault("allow", []).append(C_PUSH_ALLOW[0])))
scenario("72 push-allow: a broader git -C push allow rule is rejected", allow_c_push([C_PUSH_ASK]),
         kinds={"push-allow"}, mention=C_PUSH_ASK)
scenario("72 push-allow: a git -C push allow rule to another ref is rejected",
         allow_c_push(["Bash(git -C * push origin *)"]), kinds={"push-allow"}, mention="push origin *")
def allow_c_push_without_plain_ask(tmp):
    def change(d):
        d["permissions"]["ask"] = [r for r in d["permissions"]["ask"] if r not in (C_PUSH_ASK, "Bash(git push *)")]
        d["permissions"].setdefault("allow", []).extend(C_PUSH_ALLOW)
    edit_json(tmp, change)


scenario("72 push-ask: plain Bash(git push *) must stay asked even with the -C allow rules",
         allow_c_push_without_plain_ask, kinds={"push-ask"})

try:
    _perms = json.loads(read_repo(SETTINGS))["permissions"]
except (OSError, ValueError, KeyError):
    _perms = {}
report(all(r in (_perms.get("allow") or []) for r in C_PUSH_ALLOW),
       "72 settings.json allows exactly the two git -C factory/* pushes", f"allow is {_perms.get('allow')}")
report(C_PUSH_ASK not in (_perms.get("ask") or []), "72 settings.json no longer asks on Bash(git -C * push *)",
       "the ask rule is still there, so every pr-shepherd push prompts")
report("Bash(git push *)" in (_perms.get("ask") or []), "72 settings.json still asks on plain Bash(git push *)")
report(all(r in (_perms.get("deny") or []) for r in (
    "Bash(git -C * push --force *)", "Bash(git -C * push -f *)", "Bash(git -C * push *--force*)",
    "Bash(git -C * push *+*)", "Bash(git -C * push *--delete*)", "Bash(git -C * push * -d *)",
    "Bash(git -C * push *--mirror*)", "Bash(git -C * push * main)", "Bash(git -C * push * master)",
    "Bash(git -C * push *:main)", "Bash(git -C * push *:master)")), "72 settings.json keeps every git -C push deny rule")

scenario("10/slice1-5 push-guard: the push-guard hook removed from pr-shepherd's frontmatter",
         drop_push_guard(AGENT), kinds={"push-guard"}, where="pr-shepherd")
scenario("10/slice1-5 push-guard: the push-guard hook removed from the dispatcher's frontmatter",
         drop_push_guard(DISPATCHER), kinds={"push-guard"}, where="dispatcher")

def move_push_guard_to_post(rel):
    """Put the push-guard Bash entry under a PostToolUse key instead of PreToolUse."""
    def go(text):
        new = text.replace('    - matcher: "Bash"\n', '  PostToolUse:\n    - matcher: "Bash"\n', 1)
        if new == text:
            raise OSError(f"no Bash matcher found in {rel}")
        return new
    return lambda tmp: edit(tmp, rel, go)


scenario("slice1-5 push-guard: a push-guard entry under PostToolUse instead of PreToolUse fails",
         move_push_guard_to_post(FOREMAN), kinds={"push-guard"}, where="foreman")
scenario("slice1-5 push-guard: a push-guard entry with a matcher other than Bash fails",
         lambda tmp: edit(tmp, AGENT, lambda t: t.replace('- matcher: "Bash"', '- matcher: "Read"', 1)),
         kinds={"push-guard"}, where="pr-shepherd")

scenario("push-rule: a root without the factory-rules skill file must not pass the push guardrail check",
         lambda tmp: os.remove(os.path.join(tmp, RULES)), kinds={"push-rule", "skill-no-file"})

# --- slice 1 criteria 1, 3, 4: factory-rules on every agent, plain settings.json, factory-settings.json
scenario("slice1-1 factory-rules: an agent that doesn't list factory-rules fails",
         drop_factory_rules(IMPL), kinds={"factory-rules"}, where="implementer")
scenario("slice1-1 factory-rules: the dispatcher without factory-rules fails",
         drop_factory_rules(DISPATCHER), kinds={"factory-rules"}, where="dispatcher")
scenario("slice1-3 settings-plain: a default agent in settings.json fails",
         lambda tmp: edit_json(tmp, lambda d: d.__setitem__("agent", "dispatcher")), kinds={"settings-plain"})
scenario("slice1-3 settings-plain: hooks in settings.json fail",
         lambda tmp: edit_json(tmp, lambda d: d.__setitem__("hooks", {"Stop": []})), kinds={"settings-plain"})
scenario("slice1-4 factory-settings: factory-settings.json missing fails",
         lambda tmp: os.remove(os.path.join(tmp, FACTORY_SETTINGS)), kinds={"settings"}, where="factory-settings")
scenario("slice1-4 hook-script: a factory-settings.json hook that runs a missing script fails",
         lambda tmp: os.remove(os.path.join(tmp, "bin", "observe-event")), kinds={"hook-script"}, where="factory-settings")
# Spec of job 20261218-notify-sandbox-checks, criterion 28: the Notification hook runs bin/notify, so a missing one fails.
scenario("28 hook-script: a factory-settings.json Notification hook naming a missing bin/notify fails",
         lambda tmp: os.remove(os.path.join(tmp, "bin", "notify")), kinds={"hook-script"}, where="factory-settings")

settings = json.loads(read_repo(SETTINGS))
report(set(settings) == {"permissions"} and set(settings["permissions"]) == {"ask", "allow", "deny"},
       "slice1-3 settings.json holds only the permission ask, allow and deny lists", str(sorted(settings)))
try:
    factory_settings = json.loads(read_repo(FACTORY_SETTINGS))
except (OSError, ValueError) as error:
    factory_settings = {}
    report(False, "slice1-4 factory-settings.json is readable JSON", str(error))
hooks = factory_settings.get("hooks") or {}
for event in ("PostToolUseFailure", "PermissionDenied", "SubagentStop"):
    report(f"observe-event\\\" {event}" in json.dumps(hooks.get(event)),
           f"slice1-4 factory-settings.json runs observe-event on {event}", json.dumps(hooks.get(event))[:200])
report(set(hooks) == {"PostToolUseFailure", "PermissionDenied", "SubagentStop", "Notification"},
       "slice1-4/slice2-9 factory-settings.json has no other hooks than observe-event's and the Notification hook "
       "(push-guard lives in frontmatter)", str(sorted(hooks)))
report(factory_settings.get("crossSessionInbound") == "accept", "slice1-4 factory-settings.json accepts cross-session messages")

# --- spec of job 20261218-notify-sandbox-checks, criterion 30 (Q10): sandbox.excludedCommands in the factory settings,
# read as data. Entries are Bash permission-rule patterns (bare, or wrapped as Bash(...)); under the widest reading each
# `*` matches any text, spaces included, and an older trailing `:*` is a `*` too. A command matches an entry when the
# whole command fits its pattern.
sandbox = factory_settings.get("sandbox")
report(isinstance(sandbox, dict) and set(sandbox) == {"excludedCommands"},
       "30 factory-settings.json sets only sandbox.excludedCommands about the sandbox", json.dumps(sandbox)[:300])
excluded = sandbox.get("excludedCommands") if isinstance(sandbox, dict) else None
report(isinstance(excluded, list) and bool(excluded) and all(isinstance(e, str) and e.strip() for e in excluded),
       "30 sandbox.excludedCommands is a list of command patterns", json.dumps(excluded)[:300])
entries = [e for e in (excluded if isinstance(excluded, list) else []) if isinstance(e, str)]


def entry_pattern(entry):
    rule = entry.strip()
    if rule.startswith("Bash(") and rule.endswith(")"):
        rule = rule[len("Bash("):-1]
    if rule.endswith(":*"):
        rule = rule[:-2] + "*"
    return re.compile("".join(".*" if c == "*" else re.escape(c) for c in rule), re.S)


def matching_entries(command):
    return [e for e in entries if entry_pattern(e).fullmatch(command)]


SAMPLE_JOBS = [("/Users/dev/.local/share/ai-factory/worktrees/software-factory/20261218-notify-sandbox-checks",
                "20261218-notify-sandbox-checks"),
               ("/home/runner/ai-factory/worktrees/shop/20270101-add-cart", "20270101-add-cart"),
               ("'/Users/dev/My Factory/worktrees/p/20261218-x'", "20261218-x")]
for worktree, job in SAMPLE_JOBS:
    for command in (f"git -C {worktree} push -u origin factory/{job}", f"git -C {worktree} push origin factory/{job}"):
        report(bool(matching_entries(command)), f"30 pr-shepherd's push line matches an entry: {command}", str(entries))
for command in ("gh auth status", "gh pr list --head factory/20261218-notify-sandbox-checks --state all", "gh pr view 91",
                "gh run view 123456 --log-failed"):
    report(bool(matching_entries(command)), f"30 a bare gh call matches an entry: {command}", str(entries))
worktree = SAMPLE_JOBS[0][0]
for command in ("git status", f"git -C {worktree} status", f"git -C {worktree} commit -m 'Fix the parser'",
                f"git -C {worktree} fetch origin", f"git -C {worktree} log --oneline -5", f"git -C {worktree} add bin/notify",
                f"git -C {worktree} reset --hard origin/main", f"git -C {worktree} branch -D factory/20261218-x",
                f"git -C {worktree} worktree remove {worktree}", "git checkout main", "git config --global user.name x",
                "touch /tmp/probe", "ls -la", "bash bin/test", "rm -rf /tmp/x", "cat ~/.ssh/config", "python3 bin/assess",
                "curl https://example.com"):
    report(not matching_entries(command), f"30 no entry matches a command that is not a push or gh: {command}",
           str(matching_entries(command)))

# --- slice 1 criteria 1 and 2: the house rules moved verbatim from CLAUDE.md to the factory-rules skill
SECTIONS = ["Jobs", "Questions and approvals for the developer", "Assessment", "Before touching a project",
            "Guardrails (always apply)", "Output style"]


def section(text, title):
    found = re.search(rf"^## {re.escape(title)}\n.*?(?=^## |\Z)", text, re.M | re.S)
    return found.group(0).rstrip() if found else None


rules = read_repo(RULES)
claude = read_repo("CLAUDE.md")
for title in SECTIONS:
    report(section(rules, title) is not None, f"slice1-1 '{title}' is in the factory-rules skill")
    report(section(claude, title) is None, f"slice1-2 '{title}' is no longer in CLAUDE.md")
report(section(claude, "Agent skills") is not None, "slice1-2 CLAUDE.md keeps the Agent skills section")
report(re.findall(r"^## (.+)$", claude, re.M) == ["Agent skills"], "slice1-2 CLAUDE.md has no other section",
       str(re.findall(r"^## (.+)$", claude, re.M)))
report("factory-rules" in claude, "slice1-2 CLAUDE.md says where the factory rules live")

# --- criterion 30: the push guardrail, now in the factory-rules skill
guard = next((l for l in rules.splitlines() if "no one else pushes" in l.lower()), "")
report("pr-shepherd" in guard, "30 factory-rules push guardrail names pr-shepherd", guard[:120])
report("orchestrator pushing" not in guard, "30 factory-rules no longer says the orchestrator pushes", guard[:120])
for text in ("factory/<job-id>", "No one else pushes", "force-push"):
    report(text in guard, f"30 factory-rules push guardrail keeps '{text}'", guard[:120])
report(re.search(r"main/master|main or master", guard) is not None, "30 factory-rules push guardrail keeps no main or master", guard[:120])

# --- criteria 5, 28, 33, 35: literals the spec names
try:
    foreman = read_repo(FOREMAN)
except OSError:
    foreman = ""
report("pr-shepherd" in foreman, "5 the foreman delegates Push and PR to pr-shepherd")
report(re.search(r"^\s*\d+\.\s+pr-shepherd →", foreman, re.M) is not None, "32 the foreman has a pr-shepherd step")
report("gh pr edit --body-file summary.md" in foreman, "28 the foreman updates the PR body with gh pr edit")
try:
    expected = None
    for node in ast.parse(read_repo(os.path.join("bin", "factory-check"))).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "EXPECTED" for t in node.targets):
            expected = ast.literal_eval(node.value)
    flat = json.dumps(expected)
    report(expected is not None and "ci.md" not in flat, "33 ci.md is not in factory-check EXPECTED")
except (OSError, ValueError, SyntaxError) as error:
    report(False, "33 ci.md is not in factory-check EXPECTED", str(error))
glossary = read_repo("GLOSSARY.md")
report("**CI check**" in glossary, "35 glossary defines CI check")
report("pr-shepherd" in glossary, "35 glossary mentions pr-shepherd")
report("pr-shepherd" in read_repo("README.md"), "35 README mentions pr-shepherd")
for skill in ("feature", "fix-bug"):
    report("pr-shepherd" in read_repo(os.path.join("claude-config", "skills", skill, "SKILL.md")),
           f"35 {skill} skill mentions pr-shepherd")

# --- slice 2 criteria 1 and 11: the foreman
try:
    foreman = read_repo(FOREMAN)
except OSError:
    foreman = ""
report(bool(foreman), "slice2-1 claude-config/agents/foreman.md exists")
fields = frontmatter_fields(foreman)
report(fields.get("name", "").strip() == "foreman", "slice2-1 its name is foreman", fields.get("name", ""))
foreman_tools = fields.get("tools", "")
report({t.strip() for t in re.sub(r"Agent\([^)]*\)", "Agent", foreman_tools).split(",")}
       == {"Agent", "Read", "Grep", "Glob", "Bash", "Write", "Edit", "Skill", "SendMessage"},
       "slice2-1 the foreman's tools are its Agent(...) roster, Read, Grep, Glob, Bash, Write, Edit, Skill and "
       "SendMessage", foreman_tools)
report(re.search(r"path-guard\.sh\"?\s+factory\s+foreman", foreman) is not None,
       "slice2-1 the foreman's frontmatter runs path-guard in mode factory")
report("push-guard.sh" in foreman.split("---")[1] if foreman.startswith("---") else False,
       "slice2-1 the foreman's frontmatter runs push-guard")
report(re.search(r"^skills:\s*\n\s+- factory-rules", foreman, re.M) is not None, "slice2-1 the foreman lists factory-rules")
for literal in ("bin/foreman-state", "SendMessage", "instructions.md", "follow-up.md", "jobs/_dispatcher/session",
                "recovery", "finished"):
    report(literal in foreman, f"slice2-5 foreman.md names {literal}")
report("bin/new-job" not in foreman or re.search(r"never (?:open|run)[^.\n]*bin/new-job|bin/new-job[^.\n]*never", foreman, re.I),
       "slice2-1 the foreman never opens a job")

scenario("slice2-11 roster-unlisted: pr-shepherd missing from the foreman's Agent(...) list",
         lambda tmp: edit(tmp, FOREMAN, lambda t: re.sub(r"(Agent\([^)]*?),\s*pr-shepherd\b", r"\1", t, count=1)),
         kinds={"roster-unlisted"}, where="foreman", mention="pr-shepherd")
scenario("slice2-11 push-rule: the foreman's push text removed", lambda tmp: edit(tmp, FOREMAN, strip_word(r"\bpush\w*")),
         kinds={"push-rule"}, where="foreman")
scenario("slice2-11 push-rule: the foreman carries a git push command",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t + "\nRun `git push origin factory/x` yourself.\n"),
         kinds={"push-rule"}, where="foreman")
scenario("slice2-11 push-guard: the push-guard hook removed from the foreman's frontmatter",
         drop_push_guard(FOREMAN), kinds={"push-guard"}, where="foreman")
scenario("slice2-11 factory-rules: the foreman without factory-rules fails",
         drop_factory_rules(FOREMAN), kinds={"factory-rules"}, where="foreman")

# --- slice 3 criteria 1, 3 and 10: the dispatcher, and the orchestrator retired
report(not os.path.exists(os.path.join(root, "claude-config", "agents", "orchestrator.md")),
       "slice3-10 claude-config/agents/orchestrator.md is deleted")
try:
    dispatcher = read_repo(DISPATCHER)
except OSError:
    dispatcher = ""
report(bool(dispatcher), "slice3-1 claude-config/agents/dispatcher.md exists")
fields = frontmatter_fields(dispatcher)
report(fields.get("name", "").strip() == "dispatcher", "slice3-1 its name is dispatcher", fields.get("name", ""))
report({t.strip() for t in fields.get("tools", "").split(",")}
       == {"Read", "Grep", "Glob", "Bash", "Write", "Edit", "Skill", "SendMessage"},
       "slice3-1 the dispatcher's tools are Read, Grep, Glob, Bash, Write, Edit, Skill and SendMessage (no Agent)",
       fields.get("tools", ""))
report(re.search(r"path-guard\.sh\"?\s+factory\s+dispatcher", dispatcher) is not None,
       "slice3-1 the dispatcher's frontmatter runs path-guard in mode factory")
report("kill-window" not in dispatcher, "slice3 dispatcher.md closes windows with bin/close-foreman, not a tmux name target")
for literal in ("bin/new-job", "bin/improve start", "bin/start-foreman", "bin/close-foreman", "bin/jobs", "instructions.md",
                "follow-up.md", "handover", "foreman.state", "jobs/_intake/", "cleanup", "merged", "abandoned",
                "continue", "resume", "restart", "abandon: run Assessment and finish", "bin/project resolve"):
    report(literal in dispatcher, f"slice3-1 dispatcher.md names {literal}")

scenario("slice3-1 dispatcher-agent: a dispatcher with an Agent tool fails",
         lambda tmp: edit(tmp, DISPATCHER, lambda t: re.sub(r"^tools: ", "tools: Agent(implementer), ", t, count=1, flags=re.M)),
         kinds={"dispatcher-agent"}, where="dispatcher")
scenario("slice3-1 push-rule: the dispatcher carries a git push command",
         lambda tmp: edit(tmp, DISPATCHER, lambda t: t + "\nRun `git push origin factory/x` yourself.\n"),
         kinds={"push-rule"}, where="dispatcher")
scenario("slice3-3 dispatcher-guard: the dispatcher without its PreToolUse guard on every tool fails",
         lambda tmp: edit(tmp, DISPATCHER, lambda t: t.replace("dispatcher-guard.sh\" pretool", "dispatcher-guard.sh\" off", 1)),
         kinds={"dispatcher-guard"}, where="dispatcher")
scenario("slice3-3 dispatcher-guard: the dispatcher without its SessionStart hook fails",
         lambda tmp: edit(tmp, DISPATCHER, lambda t: t.replace("dispatcher-guard.sh\" session-start", "dispatcher-guard.sh\" off", 1)),
         kinds={"dispatcher-guard"}, where="dispatcher")
scenario("slice3-3 hook-script: a missing dispatcher-guard.sh fails",
         lambda tmp: os.remove(os.path.join(tmp, "claude-config", "hooks", "dispatcher-guard.sh")),
         kinds={"hook-script"}, where="dispatcher")

# --- gate-pages redesign criteria 1, 2, 22-28, 33, 35: the gate page layout section and the follow-up.md fields
SKILL_DECISION = os.path.join("claude-config", "skills", "decision-page", "SKILL.md")
HEADING = "## Gate page layout"


def replace_outside_heading(old, new):
    """Replace old by new on every line except the section heading line."""
    def go(text):
        return "\n".join(line if line.strip() == HEADING else line.replace(old, new) for line in text.split("\n"))
    return go


def drop_items_field(rel):
    """In the sentence that lists the follow-up.md fields, swap the `items` name for another, so the list lacks it."""
    def go(text):
        out, hit = [], False
        for line in text.split("\n"):
            if "follow-up.md" in line and "`items`" in line and "`request`" in line:
                line, hit = line.replace("`items`", "`entries`"), True
            out.append(line)
        if not hit:
            raise OSError(f"no follow-up.md field list with `items` found in {rel}")
        return "\n".join(out)
    return lambda tmp: edit(tmp, rel, go)


scenario("33 gate-layout: the foreman's 'Gate page layout' section heading is missing",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace(HEADING, "## Page layout")),
         kinds={"gate-layout"}, where="foreman", mention="Gate page layout")
scenario("33 gate-layout: the section lacks the **Merge gate** structure",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace("**Merge gate**", "Merge gate")),
         kinds={"gate-layout"}, where="foreman", mention="Merge gate")
scenario("33 gate-layout: the section lacks the **Improvement gate** structure",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace("**Improvement gate**", "Improvement gate")),
         kinds={"gate-layout"}, where="foreman", mention="Improvement gate")
scenario("33 gate-layout: the decision-page skill does not point to 'Gate page layout'",
         lambda tmp: edit(tmp, SKILL_DECISION, lambda t: t.replace("Gate page layout", "the foreman's page layout")),
         kinds={"gate-layout"}, where="decision-page", mention="Gate page layout")
scenario("33 gate-layout: the foreman's gate steps no longer point to 'Gate page layout' (heading untouched)",
         lambda tmp: edit(tmp, FOREMAN, replace_outside_heading("Gate page layout", "the page layout")),
         kinds={"gate-layout"}, where="foreman", mention="gate steps")
def drop_gate_pointer(prefix):
    """On the one **Gate:** step line that starts with prefix, replace every 'Gate page layout' (section heading untouched)."""
    def go(text):
        out, hit = [], False
        for line in text.split("\n"):
            if line.startswith(prefix):
                line, hit = line.replace("Gate page layout", "the page layout"), True
            out.append(line)
        if not hit:
            raise OSError(f"no foreman step line starting {prefix!r}")
        return "\n".join(out)
    return lambda tmp: edit(tmp, FOREMAN, go)


for _name, _prefix in (("feature step 11", "11. **Gate:**"), ("bug step 6", "6. **Gate:**"),
                       ("improvement step 5", "5. **Gate:**")):
    scenario(f"3 33 gate-layout: only the {_name} Gate: line loses its 'Gate page layout' pointer",
             drop_gate_pointer(_prefix), kinds={"gate-layout"}, where="foreman", mention="gate steps")
scenario("33 follow-up-fields: the dispatcher's follow-up.md field list lacks `items`",
         drop_items_field(DISPATCHER), kinds={"follow-up-fields"}, where="dispatcher")
scenario("33 follow-up-fields: the foreman's follow-up.md field list lacks `items`",
         drop_items_field(FOREMAN), kinds={"follow-up-fields"}, where="foreman")
scenario("33 gate-layout: the foreman no longer mentions bin/assess close-suggestion",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace("close-suggestion", "REDACTED")),
         kinds={"gate-layout"}, where="foreman", mention="close-suggestion")

# literal reports on the real repo
try:
    foreman_now = read_repo(FOREMAN)
    skill_now = read_repo(SKILL_DECISION)
except OSError:
    foreman_now = skill_now = ""
report(re.search(r"^## Gate page layout[ \t]*$", foreman_now, re.M) is not None,
       "1 foreman.md has the '## Gate page layout' section")
report("assess close-suggestion" in foreman_now, "28 foreman.md mentions assess close-suggestion")
report(bool(skill_now) and "Merge gates (feature and bug jobs)" not in skill_now,
       "2 the decision-page skill no longer holds the old 'Merge gates (feature and bug jobs)' order text")
report("Gate page layout" in skill_now, "2 the decision-page skill points to 'Gate page layout'")

# --- spec of job 20261217-improvement-checks-hooks: P2 (the PR-title rule stays), N1 (the nudge text stays) and Q8
# (the foreman's SendMessage guard stays wired). "P2.N" and "N1.N" are its acceptance criteria, "edge" its edge cases.
NUDGE_TEXT = "job `<job-id>`: reread `foreman.state`"
BRIEF = "**Brief for pr-shepherd:**"


def run_full(tmp):
    done = subprocess.run([sys.executable, "-I", "-B", os.path.join(tmp, "bin", "config-check")],
                          capture_output=True, text=True, timeout=120)
    fails = re.findall(r"^FAIL (\S+?)(?::[\w.\[\]]+)?: ([\w-]+): (.*)$", done.stdout, re.M)
    return done.returncode, done.stdout, done.stderr, fails


def judged(name, mutate, judge):
    """Copy the tree, change it, run config-check; judge(code, out, err, fails) returns a problem or None."""
    with tempfile.TemporaryDirectory() as tmp:
        make_copy(tmp)
        try:
            mutate(tmp)
        except OSError as error:
            report(False, name, f"cannot set up the case: {error}")
            return
        code, out, err, fails = run_full(tmp)
        problem = judge(code, out, err, fails)
        report(problem is None, name, f"{problem}: exit {code}: {(out + err).strip()[:400]}" if problem else "")


def replace_in(rel, old, new, flags=0, count=0):
    """Edit rel, replacing the regex old by new; fails the set-up if old is not there."""
    def go(text):
        changed, n = re.subn(old, new, text, count=count, flags=flags)
        if not n:
            raise OSError(f"{old!r} not found in {rel}")
        return changed
    return lambda tmp: edit(tmp, rel, go)


def on_brief_line(func):
    """Change only the foreman's **Brief for pr-shepherd:** line."""
    def go(text):
        lines = text.split("\n")
        hits = [i for i, l in enumerate(lines) if BRIEF in l]
        if not hits:
            raise OSError(f"no {BRIEF} line in foreman.md")
        for i in hits:
            lines[i] = func(lines[i])
        return "\n".join(lines)
    return lambda tmp: edit(tmp, FOREMAN, go)


def no_pr_title(line):
    new = re.sub(r"(?i)pr title", "pull request heading", line)
    if new == line:
        raise OSError("the brief line does not name the PR title")
    return new


def not_found(what):
    raise OSError(f"{what} not found")


def nudge(new):
    return lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace(NUDGE_TEXT, new) if NUDGE_TEXT in t
                            else not_found("the nudge text in foreman.md"))


def both(*mutations):
    def go(tmp):
        for mutate in mutations:
            mutate(tmp)
    return go


# P2.1, edge: "request line" in any case, in pr-shepherd's body or frontmatter
scenario("P2.1 pr-title: pr-shepherd's instructions say 'request line'",
         lambda tmp: edit(tmp, AGENT, lambda t: t + "\nTake the title from the request line.\n"),
         kinds={"pr-title"}, where="pr-shepherd")
scenario("P2.1 pr-title: 'Request Line' in another case counts",
         lambda tmp: edit(tmp, AGENT, lambda t: t + "\nUse the Request Line as the title.\n"),
         kinds={"pr-title"}, where="pr-shepherd")
scenario("P2 edge pr-title: 'request line' in pr-shepherd's frontmatter counts",
         replace_in(AGENT, r"^(description: .*)$", r"\1 Titles come from the request line.", re.M, 1),
         kinds={"pr-title"}, where="pr-shepherd")
scenario("P2 edge: 'request' and 'line' split across a line break do not count",
         lambda tmp: edit(tmp, AGENT, lambda t: t + "\nNever copy the request\nline by line.\n"))
# P2.2, P2.3, P2.4: the foreman's brief for pr-shepherd names the PR title
scenario("P2.2 pr-title: the foreman's Brief for pr-shepherd no longer names the PR title", on_brief_line(no_pr_title),
         kinds={"pr-title"}, where="foreman")
scenario("P2.2: 'PR title' in another case on the brief line still counts",
         on_brief_line(lambda l: re.sub(r"(?i)pr title", "pr TITLE", l) if re.search(r"(?i)pr title", l)
                       else not_found("'PR title' on the brief line")))
scenario("P2.3 pr-title: 'PR title' elsewhere in foreman.md does not stand in for the brief",
         both(on_brief_line(no_pr_title),
              lambda tmp: edit(tmp, FOREMAN, lambda t: t + "\nCheck the PR title after the merge.\n")),
         kinds={"pr-title"}, where="foreman")
scenario("P2.4 pr-title: no Brief for pr-shepherd bullet fails and says so",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace(BRIEF, "**Brief for the shepherd:**") if BRIEF in t
                          else not_found(f"{BRIEF} in foreman.md")),
         kinds={"pr-title"}, where="foreman", mention="Brief for pr-shepherd")
# P2.7 (Q6): pr-shepherd's Output block keeps its Title: line
scenario("P2.7 pr-title: pr-shepherd's Output block without its Title: line",
         replace_in(AGENT, r"^Title:[^\n]*\n", "", re.M), kinds={"pr-title"}, where="pr-shepherd")
# P2.5, P2.6, N1.5, N1.6: the unchanged copy passes
scenario("P2.5/P2.6/N1.5/N1.6: an unchanged copy of the branch's instructions passes", None)


def one_line_of(kind, where):
    def judge(code, out, err, fails):
        lines = [l for l in out.splitlines() if l.startswith("FAIL ")]
        if code == 0:
            return "config-check passed"
        if len(lines) != 1 or len(fails) != 1 or fails[0][1] != kind:
            return f"FAIL lines {lines}, expected exactly one of kind {kind}"
        if where not in fails[0][0]:
            return f"the FAIL line is located in {fails[0][0]}, expected {where}"
        if NUDGE_TEXT not in fails[0][2]:
            return "N1.1: the detail does not give the required text"
        return None
    return judge


# N1.1, N1.2, N1.3, N1.6: the exact nudge text in foreman.md
for label, text in [
    ("instructions.md in place of foreman.state", NUDGE_TEXT.replace("foreman.state", "instructions.md")),
    ("'reread' reworded to 're-read'", NUDGE_TEXT.replace("reread", "re-read")),
    ("'reread' reworded to 'read'", NUDGE_TEXT.replace("reread", "read")),
    ("'reread' in another case", NUDGE_TEXT.replace("reread", "Reread")),
    ("backticks removed around <job-id>", NUDGE_TEXT.replace("`<job-id>`", "<job-id>")),
    ("backticks removed around foreman.state", NUDGE_TEXT.replace("`foreman.state`", "foreman.state")),
    ("a space added inside", NUDGE_TEXT.replace("job `", "job  `")),
    ("a space removed inside", NUDGE_TEXT.replace(": reread", ":reread")),
    ("the text removed altogether", ""),
    ("edge: the text split across a line break", NUDGE_TEXT.replace(": reread", ":\nreread")),
]:
    judged(f"N1.2 nudge-text: {label} gives exactly one nudge-text FAIL in foreman.md", nudge(text),
           one_line_of("nudge-text", "foreman"))
scenario("N1 edge: the nudge text twice in foreman.md passes",
         lambda tmp: edit(tmp, FOREMAN, lambda t: t + f"\nAgain: ``{NUDGE_TEXT}``.\n"))
scenario("N1 edge: the nudge text outside the Nudging the dispatcher bullet passes",
         both(nudge("the nudge"), lambda tmp: edit(tmp, FOREMAN, lambda t: t + f"\nThe nudge is ``{NUDGE_TEXT}``.\n")))
judged("N1 edge: Windows line endings in foreman.md give no nudge-text FAIL",
       lambda tmp: edit(tmp, FOREMAN, lambda t: t.replace("\r\n", "\n").replace("\n", "\r\n")),
       lambda code, out, err, fails: None if not any(kind == "nudge-text" for _, kind, _ in fails)
       else "a nudge-text FAIL for a foreman.md with Windows line endings")
judged("N1 edge: foreman.md missing fails with no crash and at most one nudge-text line",
       lambda tmp: os.remove(os.path.join(tmp, FOREMAN)),
       lambda code, out, err, fails: "config-check passed" if code == 0
       else "config-check crashed" if "Traceback" in out + err
       else "more than one nudge-text FAIL" if sum(1 for _, kind, _ in fails if kind == "nudge-text") > 1 else None)


# Q8: the foreman's frontmatter runs the SendMessage guard; N1 does not depend on it.
def drop_message_guard(tmp):
    def go(text):
        if not text.startswith("---"):
            raise OSError("foreman.md has no frontmatter")
        end = text.index("\n---", 3)
        lines = text[:end].split("\n")
        at = next((i for i, l in enumerate(lines) if "message-guard" in l), None)
        start = next((i for i in range(at, -1, -1) if re.match(r"^\s*- matcher:", lines[i])), None) if at is not None else None
        if start is None:
            raise OSError("no matcher entry running message-guard in foreman.md's frontmatter")
        return "\n".join(lines[:start] + lines[at + 1:]) + text[end:]
    edit(tmp, FOREMAN, go)


def rematch_message_guard(tmp):
    def go(text):
        end = text.index("\n---", 3)
        front, n = re.subn(r'(- matcher:\s*["\']?)SendMessage(["\']?)', r"\1Read\2", text[:end], count=1)
        if not n:
            raise OSError("no SendMessage matcher in foreman.md's frontmatter")
        return front + text[end:]
    edit(tmp, FOREMAN, go)


def wiring_only(code, out, err, fails):
    kinds = {kind for _, kind, _ in fails}
    if code == 0:
        return "config-check passed"
    if len(kinds) != 1 or kinds & {"pr-title", "nudge-text"}:
        return f"kinds {sorted(kinds)}, expected one wiring kind of its own (not pr-title or nudge-text)"
    if not all("foreman" in path for path, _, _ in fails):
        return f"FAIL lines not located in foreman.md: {fails}"
    return None


judged("Q8 / N1 edge: the SendMessage guard removed from the foreman's frontmatter fails with its own kind",
       drop_message_guard, wiring_only)
judged("Q8: a guard entry whose matcher no longer covers SendMessage fails with the same kind",
       rematch_message_guard, wiring_only)

print(f"config-check-test: {'FAILED' if failed else 'OK'}")
sys.exit(1 if failed else 0)
