#!/usr/bin/env python3
"""Test the opened field of job.md against a throwaway copy of the factory.
usage: job-open-test.py        exit 1 if any case fails

Each case opens a job from the command line (`new-job` for a throwaway project, or
`improve start`) and reads the job.md it produces. The opened field must be the machine's local
time as YYYY-MM-DD HH:MM, which is shown by opening jobs in two time zones 26 hours apart.
"Criterion N" refers to the acceptance criteria of the job log timestamps spec; "stack-order spec
criterion 35" to the spec of the factory-check stack order, CI record and merged status job.
Writes only to a temporary directory and needs no git identity."""
import datetime, os, re, shutil, subprocess, sys, tempfile

root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FORMAT = "%Y-%m-%d %H:%M"
SHAPE = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}"
# POSIX TZ values need no time zone database. Their sign is reversed: -14 is 14 hours ahead of UTC.
ZONES = [("UTC+14", "AAA-14", 14), ("UTC-12", "BBB+12", -12)]
TYPES = ["feature", "bug", "release", "incident"]

def environment(base, tz):
    """The caller's environment without anything that could point git or the factory elsewhere."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "FACTORY_"))}
    env.update(HOME=base, XDG_CONFIG_HOME=base, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               PYTHONDONTWRITEBYTECODE="1", TZ=tz)
    return env

def run(cwd, env, *cmd):
    done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"{' '.join(cmd)}: exit {done.returncode}: {done.stderr or done.stdout}")
    return done.stdout

def commit_all(repo, env):
    run(repo, env, "git", "init", "-q", "-b", "main")
    run(repo, env, "git", "add", ".")
    run(repo, env, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")

def build(base, env):
    """A factory holding only what opening a job needs, and one registered project."""
    factory, project = os.path.join(base, "factory"), os.path.join(base, "project")
    for rel in ("bin/new-job", "bin/project", "bin/improve", "jobs/_template/job.md"):
        os.makedirs(os.path.dirname(os.path.join(factory, rel)), exist_ok=True)
        shutil.copy(os.path.join(root, rel), os.path.join(factory, rel))
    commit_all(factory, env)
    os.makedirs(project)
    with open(os.path.join(project, "README.md"), "w", encoding="utf-8") as handle:
        handle.write("# Throwaway\n")
    commit_all(project, env)
    run(factory, env, "bash", "bin/project", "add", project, "throwaway")
    return factory

def open_job(command, tz, offset):
    """Open a job with `command` in time zone tz. Returns (job.md text, time before, time after)."""
    base = os.path.realpath(tempfile.mkdtemp(prefix="job-open-test-"))
    try:
        env = environment(base, tz)
        factory = build(base, env)
        zone = datetime.timezone(datetime.timedelta(hours=offset))
        before = datetime.datetime.now(zone).strftime(FORMAT)
        output = run(factory, env, *command)
        after = datetime.datetime.now(zone).strftime(FORMAT)
        job_dir = re.search(r"^job_dir=(.+)$", output, re.M).group(1)
        with open(os.path.join(job_dir, "job.md"), encoding="utf-8") as handle:
            return handle.read(), before, after
    finally:
        shutil.rmtree(base, ignore_errors=True)

def opened(text):
    """The values of every `- **Opened:**` field."""
    return [v.strip() for v in re.findall(r"^- \*\*Opened:\*\*(.*)$", text, re.M)]

def decisions(text):
    found = re.search(r"^## Decisions by the developer\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1).strip() if found else None

def format_problem(text):
    values = opened(text)
    if len(values) == 1 and re.fullmatch(SHAPE, values[0]):
        return None
    return f"wanted one opened field as YYYY-MM-DD HH:MM, got {values}"

def local_time_problem(text, before, after):
    # The fixed-width format sorts in time order, so the strings compare as times.
    values = opened(text)
    if len(values) == 1 and re.fullmatch(SHAPE, values[0]) and before <= values[0] <= after:
        return None
    return f"wanted a local time from '{before}' to '{after}', got {values}"

def placeholder_problem(text):
    values = opened(text)
    if len(values) == 1 and values[0] and "<" not in values[0] and "YYYY" not in values[0]:
        return None
    return f"the opened field is missing or still a placeholder: {values}"

def status_problem(text):
    # Stack-order spec criterion 35: a new job starts as `new`, with no leftover list of statuses.
    values = [v.strip() for v in re.findall(r"^- \*\*Status:\*\*(.*)$", text, re.M)]
    if values == ["new"]:
        return None
    return f"wanted one Status line '- **Status:** new', got {values}"

def template_status_problem():
    # Stack-order spec criterion 35: the job template's Status list includes `merged`.
    with open(os.path.join(root, "jobs", "_template", "job.md"), encoding="utf-8") as handle:
        found = re.search(r"^- \*\*Status:\*\*(.*)$", handle.read(), re.M)
    listed = [v.strip() for v in found.group(1).split("|")] if found else []
    if "merged" in listed:
        return None
    return f"the template's Status list should include 'merged', got {listed}"

def example_problem(text):
    with open(os.path.join(root, "jobs", "_template", "job.md"), encoding="utf-8") as handle:
        wanted = decisions(handle.read())
    got = decisions(text)
    if wanted and got == wanted and not re.search(r"\d{4}-\d{2}-\d{2}", got):
        return None
    return f"the Decisions by the developer example should be as in the template ({wanted!r}), got {got!r}"

jobs = [(f"{kind} job", ["bash", "bin/new-job", kind, "case", "--project", "throwaway"], "1", "2") for kind in TYPES]
jobs.append(("improvement job", ["python3", "-I", "-B", "bin/improve", "start", "case"], "5", "5"))

failed = 0
def report(name, problem):
    global failed
    failed += bool(problem)
    print(f"{'FAIL' if problem else 'ok  '} {name}" + (f": {problem}" if problem else ""))

for label, command, format_criterion, time_criterion in jobs:
    for zone_label, tz, offset in ZONES:
        name = f"{label}, {zone_label}"
        try:
            text, before, after = open_job(command, tz, offset)
        except Exception as error:
            report(f"{name}: opens", str(error))
            continue
        report(f"criterion {format_criterion}: {name}: opened field has date and time", format_problem(text))
        report(f"criterion {time_criterion}: {name}: opened field is the local time of opening",
               local_time_problem(text, before, after))
        if label != "improvement job":
            report(f"criterion 3: {name}: no opened placeholder remains", placeholder_problem(text))
            report(f"criterion 3: {name}: decision example is not filled in", example_problem(text))
            report(f"stack-order spec criterion 35: {name}: Status is new with no leftover list", status_problem(text))

report("stack-order spec criterion 35: the job template's Status list includes merged", template_status_problem())

print("job-open-test: " + ("FAILED" if failed else "OK"))
sys.exit(1 if failed else 0)
