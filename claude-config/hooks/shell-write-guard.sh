#!/usr/bin/env bash
# PreToolUse guard for Bash, run for the foreman and the dispatcher. Refuses a shell command that writes under the
# factory's jobs/ folder (the jobs folder itself or anything in it), so their job files change only through Write
# and Edit, which path-guard checks. Under jobs/ a shell write is refused even where Write would be allowed.
#   Callers judged: agent_type foreman or dispatcher. No agent_type counts as the foreman when FACTORY_JOB is set,
#   otherwise as the dispatcher (as path-guard does). Any other agent_type (a specialist) is allowed, unlogged.
#   Writes judged: redirects to a file (> >> >| &> &>> N> N>> >&file <>) on any command, including a heredoc or
#   here-string command, factory commands and git; tee's files; sed -i / --in-place and perl -i files; the
#   destination of cp, install, ln and rsync (-t / --target-directory, else the last operand); mv's sources and
#   destination (a move out of jobs/ deletes there); the operands of touch, truncate, rm, rmdir and mkdir; dd of=.
#   Reads (<, cat, grep, sed without -i, ...), fd duplication (2>&1, >&2) and /dev/null are not writes.
#   Inline code of python*, perl, ruby or node (-c, -e, -E, --eval, -p, or a heredoc or here-string it reads as
#   its script) is refused when it has a write operation (a w/a/x/+ mode literal, a Perl open with > or +<,
#   write_text, write_bytes, writeFile, appendFile, File.write, rename, replace, remove, unlink, rmtree, copy or
#   move) and a path with a jobs segment; code that only reads is allowed. The command inside sh/bash/zsh -c '...'
#   and eval ... is judged too, one level deep. A plain cd or pushd to a literal directory moves the base for
#   later relative targets in the same command; cd -, popd or a directory that can't be resolved makes it unknown.
#   Targets are resolved as the shell would before comparing real paths: a leading ~ and $HOME,
#   $CLAUDE_PROJECT_DIR, $XDG_DATA_HOME and $TMPDIR (as $X or ${X}) are expanded, a relative path is joined to the
#   payload's cwd (else the install directory), . and .. are normalised and symlinks are followed. A target that
#   can't be resolved (another variable, a command substitution) is refused only if its text names a jobs path
#   segment; so is a command that can't be split into words (unbalanced quotes). Text inside quotes and heredoc
#   bodies is data: a commit message that mentions `> jobs/x` writes nothing.
#
# Usage (from the frontmatter of the dispatcher and the foreman): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/shell-write-guard.sh"
# The PreToolUse payload comes on stdin; the install directory is $CLAUDE_PROJECT_DIR, else the working directory.
# Exit 0 allows the call and prints nothing. Exit 2 refuses it, with the refused path on stderr, and appends a
# PathGuardBlock event (tool Bash, target the refused path, never the command text) to metrics/events.jsonl through
# bin/observe-event. Any other exit is an internal error, which does not block the call: only a decided refusal
# exits 2. A payload that is not JSON or has no command is allowed. Nothing is ever printed on stdout, so the hook
# can only add refusals, never allow what another hook or the settings refuse.
#
# Limits: bash parsing here is approximate. It doesn't see commands hidden in scripts, aliases, functions, xargs
# input or find -exec, nor paths built in variables set earlier in the same command (unless the text still names
# a jobs segment), nor a script that bash or sh reads from a heredoc, nor sh -c nested two levels deep. Quotes are
# removed before expansion, so a single-quoted '$HOME/...' is read as expanded. The cd base ignores subshell
# scope. A replace call or a one-letter string such as 'a' in inline code that names a jobs path can over-refuse.
# A `<<` inside arithmetic is read as a heredoc. Writes by specialists, and writes outside jobs/, are not judged.

input="$(cat)"

IFS= read -r -d '' code <<'PY'
import json, os, re, sys

EXPAND = ("HOME", "CLAUDE_PROJECT_DIR", "XDG_DATA_HOME", "TMPDIR")
JOBS_SEGMENT = re.compile(r"(^|/)jobs(/|$)")
OPERATORS = ("&>>", "<<<", "<<-", "&&", "||", "|&", ";;", ">>", ">|", ">&", "<&", "<>", "<<", "&>",
             ">", "<", "|", "&", ";", "(", ")")
FD_REDIRECTS = {">", ">>", ">|", ">&", "<", "<&", "<>", "<<", "<<-", "<<<"}  # may follow an fd number, as in 2>
SEPARATORS = {"\n", ";", ";;", "&", "&&", "||", "|", "|&", "(", ")"}
WRITES = {">", ">>", ">|", "&>", "&>>", "<>"}


def lex(text):
    """(tokens, heredoc bodies) of a shell command. A token is ("w", word) with quotes and escapes removed, or
    ("op", operator), where a newline is an operator. An fd number before a redirect is dropped, and a comment is
    skipped. Heredoc bodies are cut out and kept in order. Raises ValueError on an unbalanced quote."""
    tokens, bodies, pending = [], [], []
    word, started, delimiter = [], False, None
    i, n = 0, len(text)

    def end_word():
        nonlocal word, started, delimiter
        if started:
            token = "".join(word)
            if delimiter:
                pending.append((token, delimiter == "<<-"))
                delimiter = None
            tokens.append(("w", token))
        word, started = [], False

    while i < n:
        c = text[i]
        if c == "\\":
            if text.startswith("\n", i + 1):  # a line continuation
                i += 2
                continue
            word.append(text[i + 1:i + 2])
            started, i = True, i + 2
        elif c == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise ValueError("unbalanced single quote")
            word.append(text[i + 1:end])
            started, i = True, end + 1
        elif c == '"':
            started, i = True, i + 1
            while True:
                if i >= n:
                    raise ValueError("unbalanced double quote")
                c = text[i]
                if c == '"':
                    i += 1
                    break
                if c == "\\" and i + 1 < n and text[i + 1] in '$`"\\\n':
                    word.append("" if text[i + 1] == "\n" else text[i + 1])
                    i += 2
                    continue
                word.append(c)
                i += 1
        elif c in " \t\r":
            end_word()
            i += 1
        elif c == "\n":
            end_word()
            tokens.append(("op", "\n"))
            i += 1
            for end_text, strip_tabs in pending:  # the bodies of this line's heredocs follow it
                lines = []
                while i < n:
                    end = text.find("\n", i)
                    end = n if end < 0 else end
                    line, i = text[i:end], end + 1
                    if (line.lstrip("\t") if strip_tabs else line) == end_text:
                        break
                    lines.append(line)
                bodies.append("\n".join(lines))
            pending.clear()
        elif c == "#" and not started:
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif c in ";&|()<>":
            op = next(o for o in OPERATORS if text.startswith(o, i))
            if op in FD_REDIRECTS and started and "".join(word).isdigit():
                word, started = [], False
            else:
                end_word()
            tokens.append(("op", op))
            i += len(op)
            if op in ("<<", "<<-"):
                delimiter = op
        else:
            word.append(c)
            started, i = True, i + 1
    end_word()
    return tokens, bodies


def segments(tokens, bodies):
    """The simple commands of a token list, split at pipes, lists, subshells and groups' separators. Each is
    {"words": [...], "writes": [redirect targets], "stdin": [heredoc bodies and here-strings]}."""
    found, current, bodies = [], {"words": [], "writes": [], "stdin": []}, iter(bodies)
    i = 0
    while i < len(tokens):
        kind, value = tokens[i]
        i += 1
        if kind == "w":
            current["words"].append(value)
            continue
        if value in SEPARATORS:
            found.append(current)
            current = {"words": [], "writes": [], "stdin": []}
            continue
        target = None
        if i < len(tokens) and tokens[i][0] == "w":
            target = tokens[i][1]
            i += 1
        if value in ("<<", "<<-"):
            current["stdin"].append(next(bodies, ""))
        elif target is None:
            continue
        elif value == "<<<":
            current["stdin"].append(target)
        elif value in WRITES or (value == ">&" and not re.fullmatch(r"\d+-?|-", target)):
            current["writes"].append(target)
    found.append(current)
    return found


ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")
PREFIXES = {"!", "{", "}", "if", "then", "else", "elif", "fi", "do", "done", "while", "until", "esac"}
WRAPPERS = {"env": "uSC", "sudo": "ugCDhpRrTtU", "nice": "n", "exec": "a", "command": "", "time": "", "nohup": ""}


def command_words(words):
    """The words from the command name on, past assignments, keywords and wrappers such as env, command or sudo."""
    i = 0
    while i < len(words):
        word = words[i]
        i += 1
        if ASSIGNMENT.match(word) or word in PREFIXES:
            continue
        if word not in WRAPPERS:
            return words[i - 1:]
        while i < len(words) and words[i].startswith("-") and words[i] != "-":  # the wrapper's own options
            i += 1
            if words[i - 1] == "--":
                break
            if len(words[i - 1]) == 2 and words[i - 1][1] in WRAPPERS[word]:
                i += 1
    return []


def parse(args, values="", attached="", long_values=(), stop_at_operand=False):
    """(operands, options) of a command's arguments, read as getopt does. options maps each option ("-t",
    "--in-place") to its values, None for a flag. A short option in `values` takes the rest of its word or else the
    next word; one in `attached` takes only the rest of its word. A long option in `long_values` may take the next word."""
    operands, options, i = [], {}, 0
    while i < len(args):
        arg = args[i]
        i += 1
        if operands and stop_at_operand:
            operands.append(arg)
        elif arg == "--":
            operands += args[i:]
            break
        elif arg.startswith("--"):
            key, eq, value = arg.partition("=")
            if not eq and key in long_values and i < len(args):
                eq, value, i = "=", args[i], i + 1
            options.setdefault(key, []).append(value if eq else None)
        elif arg.startswith("-") and arg != "-":
            for k, letter in enumerate(arg[1:], 2):
                if letter in values or letter in attached:
                    value = arg[k:]
                    if not value and letter in values and i < len(args):
                        value, i = args[i], i + 1
                    options.setdefault("-" + letter, []).append(value)
                    break
                options.setdefault("-" + letter, []).append(None)
        else:
            operands.append(arg)
    return operands, options


def command_targets(name, args):
    """The files a command writes through its arguments: tee's files, sed -i's and perl -i's files, the destination
    of cp, install, ln and rsync, mv's sources and destination, the operands of touch, truncate, rm, rmdir and
    mkdir, and dd's of=."""
    if name == "tee":
        return parse(args)[0]
    if name == "sed":
        # macOS sed takes the suffix as the next word: drop an empty one (sed -i '' ...).
        args = [a for k, a in enumerate(args) if not (a == "" and k and args[k - 1] == "-i")]
        operands, options = parse(args, values="efl", attached="i", long_values=("--expression", "--file", "--line-length"))
        if "-i" not in options and "--in-place" not in options:
            return []
        scripted = {"-e", "-f", "--expression", "--file"} & set(options)
        return operands if scripted else operands[1:]
    if name == "perl":
        operands, options = parse(args, values="eE", attached="iIMmCl0xdD", stop_at_operand=True)
        if "-i" not in options:
            return []
        return operands if {"-e", "-E"} & set(options) else operands[1:]
    if name in ("cp", "install", "ln", "rsync", "mv"):
        values = {"cp": "tS", "install": "tmogS", "ln": "tS", "rsync": "eTf", "mv": "tS"}[name]
        operands, options = parse(args, values=values, long_values=("--target-directory",))
        directory = [v for key in ("-t", "--target-directory") for v in options.get(key, []) if v]
        if name == "mv":
            return operands + directory
        if name == "install" and "-d" in options:
            return operands
        if directory:
            return directory
        if name == "ln" and len(operands) == 1:  # ln <target> links into the working directory
            return [os.path.basename(operands[0].rstrip("/"))]
        return operands[-1:] if len(operands) > 1 else []
    if name in ("touch", "truncate", "rm", "rmdir", "mkdir"):
        values = {"touch": "rtdA", "truncate": "sro", "mkdir": "m"}.get(name, "")
        return parse(args, values=values)[0]
    if name == "dd":
        return [a[3:] for a in args if a.startswith("of=")]
    return []


INTERPRETER = re.compile(r"python[0-9.]*|perl|ruby|node")
# For each interpreter: (option letters whose value is inline code, letters taking a value, letters taking only
# the rest of their word, long options whose value is inline code).
INTERPRETER_OPTIONS = {"python": ("c", "WXm", "", ()), "perl": ("eE", "", "iIMmCl0xdD", ()),
                       "ruby": ("e", "Ir", "iKWT0lFCx", ()), "node": ("ep", "r", "", ("--eval", "--print"))}
WRITE_CODE = re.compile(r"""["'][rbtU]*[wax+][rwabxtU+]*["']|\bopen\b[^;\n]*?["']\s*(?:\+<|>)|"""
                        r"\b(?:write_text|write_bytes|writeFile\w*|appendFile\w*|File\.write|rename\w*|replace|remove"
                        r"|unlink\w*|rmtree|copy\w*|move)\b")
PATH_RUN = re.compile(r"[\w.~$/{}%@+=:,-]+")
BARE_JOBS = re.compile(r"""(?<=["'])jobs(?=["'])""")


def inline_targets(name, args, stdin):
    """(target, unresolvable) for each path with a jobs segment in an interpreter's inline code (-c, -e, --eval, or a
    heredoc or here-string it reads as its script), when that code has a write operation."""
    code_letters, values, attached, long_code = INTERPRETER_OPTIONS["python" if name.startswith("python") else name]
    operands, options = parse(args, values=code_letters + values, attached=attached, long_values=long_code + ("--require",),
                              stop_at_operand=True)
    code = [v for key in ["-" + c for c in code_letters] + list(long_code) for v in options.get(key, []) if v]
    if not code and "-m" not in options and (not operands or operands[0] == "-"):
        code = stdin
    found = []
    for text in code:
        if WRITE_CODE.search(text):
            # A path is a run with a slash and a jobs segment, or a whole "jobs" string literal (as in a path join).
            runs = [run.strip(",:=+") for run in PATH_RUN.findall(text) if "/" in run] + BARE_JOBS.findall(text)
            found += [(run, "%" in run) for run in runs if JOBS_SEGMENT.search(run)]
    return found


def nested_command(name, args):
    """The command text inside sh/bash/zsh -c '...' or eval ..., or None."""
    if name == "eval":
        return " ".join(args)
    if name not in ("sh", "bash", "zsh"):
        return None
    i, has_c = 0, False
    while i < len(args) and args[i][:1] in ("-", "+") and len(args[i]) > 1:
        option = args[i]
        i += 1
        if option == "--":
            break
        if not option.startswith("--") and "c" in option[1:]:
            has_c = True
        if option in ("-o", "+o", "-O", "+O"):  # takes an option name
            i += 1
    return args[i] if has_c and i < len(args) else None


def judge(text, base, depth=0):
    """Yield (target, base) for each write target of a command, in order. base resolves a relative target (None:
    unknown). A plain cd or pushd moves base for the later parts; depth 0 also judges one level of sh -c and eval."""
    try:
        tokens, bodies = lex(text)
    except ValueError:  # unbalanced quotes: can't tell words apart, so every piece is an unresolved target
        for piece in text.split():
            yield piece, None
        return
    for segment in segments(tokens, bodies):
        for target in segment["writes"]:
            yield target, base
        words = command_words(segment["words"])
        if not words:
            continue
        name, args = os.path.basename(words[0]), words[1:]
        if name in ("cd", "pushd"):
            rest = [a for a in args if not (a.startswith("-") and a != "-")]
            if not rest:
                base = os.environ.get("HOME") or None
            else:
                base = None if rest[0] == "-" or rest[0].startswith("+") else resolve(rest[0], base)
            continue
        if name == "popd":
            base = None
            continue
        for target in command_targets(name, args):
            yield target, base
        if INTERPRETER.fullmatch(name):
            for target, unresolvable in inline_targets(name, args, segment["stdin"]):
                yield target, None if unresolvable else base
        inner = nested_command(name, args) if depth == 0 else None
        if inner is not None:
            yield from judge(inner, base, 1)


def resolve(word, base):
    """The real absolute path of a target, or None when it can't be resolved."""
    text = "$HOME" + word[1:] if word == "~" or word.startswith("~/") else word

    def value(found):
        name = found.group(1) or found.group(2)
        if name not in EXPAND or not os.environ.get(name):
            raise LookupError(name)
        return os.environ[name]

    try:
        text = re.sub(r"\$\{(\w+)\}|\$(\w+)", value, text)
    except LookupError:
        return None
    if any(c in text for c in "$`{}") or text.startswith("~"):
        return None
    if not os.path.isabs(text):
        if base is None:
            return None
        text = os.path.join(base, text)
    return os.path.realpath(os.path.normpath(text))


def main():
    try:
        data = json.loads(sys.argv[1])
    except ValueError:
        return 0
    tool_input = data.get("tool_input") if isinstance(data, dict) else None
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not command.strip():
        return 0
    agent = data.get("agent_type") or ""
    caller = agent if isinstance(agent, str) and agent else ""
    if not caller:
        caller = "foreman" if os.environ.get("FACTORY_JOB") else "dispatcher"
    elif caller not in ("foreman", "dispatcher"):
        return 0
    install = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    jobs = os.path.realpath(os.path.join(install, "jobs"))
    cwd = data.get("cwd")
    start = cwd if isinstance(cwd, str) and os.path.isabs(cwd) else install
    for target, base in judge(command, start):
        if not target or target == "/dev/null":
            continue
        path = resolve(target, base)
        if path is None:
            refused = target if JOBS_SEGMENT.search(target) else None
        else:
            refused = path if path == jobs or path.startswith(jobs + os.sep) else None
        if refused is None:
            continue
        # The event names the refused path, never the command, which may hold secrets.
        event = {"tool_name": "Bash", "session_id": data.get("session_id"), "tool_input": {"file_path": refused},
                 "error": "shell write blocked by shell-write-guard"}
        if agent:
            event["agent_type"] = agent
        print(json.dumps(event))
        sys.stderr.write(
            f"shell-write-guard: {caller} may not write '{refused}' through the shell: it is under the factory's "
            "jobs/ folder. Use the Write or Edit tool for this file. Don't retry it through the shell; if Write or "
            "Edit can't do it either, stop and report the refusal as blocking.\n")
        return 2
    return 0


try:
    sys.exit(main())
except Exception as error:  # an internal error must not block the call
    sys.stderr.write(f"shell-write-guard: internal error: {type(error).__name__}: {error}\n")
    sys.exit(1)
PY

event="$(python3 -I -c "$code" "$input")"
rc=$?
if [ "$rc" -eq 0 ]; then
  exit 0
fi
if [ "$rc" -ne 2 ] || [ -z "$event" ]; then
  exit 1  # an internal error, or a refusal with no event: never blocks
fi
factory="${CLAUDE_PROJECT_DIR:-$(pwd)}"
printf '%s' "$event" | python3 -I "$factory/bin/observe-event" PathGuardBlock >/dev/null 2>&1
exit 2
