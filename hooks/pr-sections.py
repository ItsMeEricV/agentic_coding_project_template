#!/usr/bin/env python3
"""Checks pull request text for the pull-request-creator skill's sections.

Modes: `call` reads a hook event that names infinitary-change-axi, `merge` prints
what a `gh pr merge` command merges, `pull` reads that pull request's JSON.
Exit 2 stops the call, and main() uses it for its own failures too; the shell
hook stops on any non-zero code.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

APP = "infinitary-change-axi"
APP_TOOL = "mcp__infinitary__app_command"
SKILL = Path.home() / ".claude/skills/pull-request-creator/SKILL.md"
HEADING = re.compile(r"^\*\*(.+?)\*\*[ \t]*\n-{3,}[ \t]*$", re.M)
TRAILER = re.compile(r"^Co-Authored-By:[ \t]*\S.*$", re.M)
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{"}
# Programs that run another. Their options take values in many ways, so the run
# program is found by name among their words.
RUNNERS = {"builtin", "command", "env", "exec", "nice", "nohup", "stdbuf", "sudo", "time", "timeout", "xargs"}
RUN = {"gh", APP, "bash", "sh", "zsh", "eval"}
# A quoted tag may hold anything; a bare one never starts with a digit, unlike a shift.
HEREDOC = re.compile(r"""<<(-?)[ \t]*(?:'([^'\n]+)'|"([^"\n]+)"|\\?([^\s;&|()<>'"\\\d][^\s;&|()<>'"]*))""")
# `"$(cat <<'TAG' ...)"` with a quoted tag is literal text, so its body is known.
CAT_HEREDOC = re.compile(r"""\$\(cat <<(-?)[ \t]*(?:'([^'\n]+)'|"([^"\n]+)"|\\([^\s)]+))\n(.*?)\n\t*(?:\2|\3|\4)\n\s*\)""", re.S)
# gh flags that take the next word as their value.
GH_VALUE_FLAGS = {"--repo", "--author-email", "--body", "--body-file", "--match-head-commit", "--subject"}
GH_VALUE_SHORTS = "RAbFt"
# A code fence, at any indent: it closes on a fence at least as long, or at the end.
FENCE = r"^[ \t]*(?:(`{3,})[^`\n]*$.*?(?:^[ \t]*\1`*[ \t]*$|\Z)|(~{3,}).*?(?:^[ \t]*\2~*[ \t]*$|\Z))"


class Stop(Exception):
    pass


# ---- the description ----


def mask(text):
    """Blank out code fences and HTML comments, keeping offsets, so a quoted heading is not one."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(rf"<!--.*?-->|{FENCE}", blank, text, flags=re.S | re.M)


def sections(text):
    """(name, content) per heading, in order. A trailer ends the section it sits in."""
    masked = mask(text)
    found = list(HEADING.finditer(masked))
    out = []
    for i, m in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        trailer = TRAILER.search(masked, m.end(), end)
        out.append((m.group(1).strip(), text[m.end() : trailer.start() if trailer else end]))
    return out


def lines(content):
    """The lines that say something: no comments, bare bullets or fence marks."""
    content = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    return [s for s in (l.strip() for l in content.split("\n")) if re.sub(r"^(`{3,}|~{3,})\w*$|[-*•\s]", "", s)]


def template():
    block = re.search(r"^## Body template.*?^````markdown\n(.*?)^````[ \t]*$", SKILL.read_text(encoding="utf-8"), re.S | re.M)
    if not block or not sections(block.group(1)):
        raise Stop(f"PR sections: no Body template found in {SKILL}.")
    return block.group(1)


def problems(body):
    want = template()
    wanted = sections(want)
    names = [name for name, _ in wanted]
    body = body.replace("\r\n", "\n")
    found = sections(body)
    got = {}
    for name, content in found:
        got.setdefault(name, content)

    out = [f"Missing: {name}" for name in names if name not in got]
    if not out and [name for name, _ in found if name in names] != names:
        out.append("Out of order: keep the skill's order, each heading once")
    for name, content in wanted:
        if name not in got:
            continue
        written, stock = lines(got[name]), lines(content)
        # A template line with a [slot] outside a code fence is a placeholder to replace.
        slots = {l for l in lines(mask(content)) if re.search(r"\[.+?\]", l)}
        if not written:
            out.append(f"Empty: {name}")
        elif all(l in stock for l in written) or slots.intersection(written):
            out.append(f"Still the template's own text: {name}")

    masked = mask(body)
    last = max((m.end() for m in HEADING.finditer(masked) if m.group(1).strip() == names[-1]), default=0)
    stock_trailers = {m.group(0).strip() for m in TRAILER.finditer(want)}
    if not any(m.group(0).strip() not in stock_trailers for m in TRAILER.finditer(masked, last)):
        out.append("Missing: a Co-Authored-By line, with the model, after the last section")
    return out


def require(body, where):
    found = problems(body)
    if found:
        raise Stop(
            "PR sections: this pull request is not ready.\n- "
            + "\n- ".join(found)
            + f"\nFill the pull-request-creator skill's Body template {where}"
        )


# ---- whose repository ----


def owner_in(url):
    parts = [p for p in re.split(r"[/:]", url.strip().rstrip("/").removesuffix(".git")) if p]
    return parts[-2].lower() if len(parts) > 1 else None


def origin_owner(folder):
    """The owner of the folder's origin remote, or None where there is none."""
    run = subprocess.run(["git", "-C", str(folder), "config", "--get", "remote.origin.url"], capture_output=True, text=True)
    if run.returncode == 1:
        return None
    if run.returncode != 0:
        raise Stop(f"PR sections: could not read the git remote of {folder}: {run.stderr.strip()}")
    return owner_in(run.stdout)


def own_owner():
    owner = origin_owner(Path(__file__).resolve().parent)
    if not owner:
        raise Stop("PR sections: the hook's own repository has no origin remote to take the owner from.")
    return owner


# ---- the command line ----


class Word(str):
    expands = False  # holds a variable or substitution only the shell can resolve


def commands(line):
    """A shell line as commands of words. Comments, redirections and heredoc bodies are dropped.

    "(" and ")" stand between them where a subshell or substitution opens and closes.
    """
    out = []
    lex(line, 0, None, out)
    return out


def lex(line, i, closer, out):
    """Add the commands from i up to closer (")" or a backtick) to out; return where it ends."""
    words, word, expands = [], None, False
    pending, redirect, depth = [], False, 0

    def add(text):
        nonlocal word
        word = (word or "") + text

    def end_word():
        nonlocal word, expands, redirect
        if word is not None:
            if not redirect:
                w = Word(word)
                w.expands = expands
                words.append(w)
            redirect = False
        word, expands = None, False

    def end_command():
        nonlocal words
        end_word()
        if words:
            out.append(words)
        words = []

    def substitution(i):
        """At `$(` or a backtick: its commands run too, and the word keeps a stand-in value."""
        nonlocal expands
        expands = True
        add("$()")
        if line.startswith("$((", i):
            level, i = 0, i + 1
            while i < len(line):
                level += {"(": 1, ")": -1}.get(line[i], 0)
                i += 1
                if not level:
                    return i
            raise ValueError("unterminated arithmetic")
        out.append("(")
        i = lex(line, i + 1, "`", out) if line[i] == "`" else lex(line, i + 2, ")", out)
        out.append(")")
        return i

    while i < len(line):
        c = line[i]
        if c == closer and not depth:
            end_command()
            return i + 1
        if c == "\\":
            if line[i + 1 : i + 2] != "\n":
                add(line[i + 1 : i + 2])
            i += 2
        elif c == "'":
            end = line.find("'", i + 1)
            if end < 0:
                raise ValueError("unterminated quote")
            add(line[i + 1 : end])
            i = end + 1
        elif line.startswith("$'", i):
            quoted = re.compile(r"\$'((?:\\.|[^'\\])*)'", re.S).match(line, i)
            if not quoted:
                raise ValueError("unterminated quote")
            add(quoted.group(1))
            expands = True
            i = quoted.end()
        elif c == '"':
            add("")
            i += 1
            while i < len(line) and line[i] != '"':
                heredoc = CAT_HEREDOC.match(line, i)
                if heredoc:
                    body = heredoc.group(5)
                    add(re.sub(r"(?m)^\t+", "", body) if heredoc.group(1) else body)
                    i = heredoc.end()
                elif line[i] == "\\" and line[i + 1 : i + 2] in ('"', "\\", "$", "`", "\n"):
                    add(line[i + 1].replace("\n", ""))
                    i += 2
                elif line[i] == "`" or line.startswith("$(", i):
                    i = substitution(i)
                else:
                    if re.match(r"\$[\w{]", line[i : i + 2]):
                        expands = True
                    add(line[i])
                    i += 1
            if i >= len(line):
                raise ValueError("unterminated quote")
            i += 1
        elif c == "`" or line.startswith("$(", i):
            i = substitution(i)
        elif c == "#" and word is None:
            end = line.find("\n", i)
            i = len(line) if end < 0 else end
        elif c in "<>" or line.startswith("&>", i):
            heredoc = HEREDOC.match(line, i)
            if word is not None and word.isdigit():
                word = None
            end_word()
            if heredoc and not line.startswith("<<<", i):
                pending.append((heredoc.group(1), next(filter(None, heredoc.groups()[1:]))))
                i = heredoc.end()
            else:
                while i < len(line) and line[i] in "<>&|":
                    i += 1
                redirect = True
        elif c in " \t\r":
            end_word()
            i += 1
        elif c == "\n":
            end_command()
            i += 1
            for dash, tag in pending:
                indent = r"\t*" if dash else ""
                end = re.compile(rf"^{indent}{re.escape(tag)}$", re.M).search(line, i)
                if not end:  # or a shift read as a heredoc, which would hide every later line
                    raise ValueError("unterminated heredoc")
                i = end.end() + 1
            pending = []
        elif c in ";&|()":
            end_command()
            if c == "(":
                depth += 1
                out.append("(")
            elif c == ")" and depth:  # a `case` pattern's ")" closes nothing
                depth -= 1
                out.append(")")
            i += 1
        else:
            if c == "$":
                expands = True
            add(c)
            i += 1
    if closer:
        raise ValueError("unterminated substitution")
    end_command()
    return i


def program(words):
    """The words from the program a command runs, past assignments and shell keywords."""
    i = 0
    while i < len(words) and (words[i] in KEYWORDS or re.match(r"\w+=", words[i])):
        i += 1
    words = words[i:]
    if words and os.path.basename(words[0]) in RUNNERS:
        return next((words[j:] for j in range(1, len(words)) if os.path.basename(words[j]) in RUN), words)
    return words


def option(args, flag):
    """The value given to a flag, as a Word, or None. The app reads `_` in a flag as `-`."""
    for i, arg in enumerate(args):
        if arg == "--":
            break
        name, equals, rest = arg.partition("=")
        if name.startswith("--"):
            name = "--" + name[2:].replace("_", "-")
        if name != flag:
            continue
        if equals:
            value = Word(rest)
            value.expands = arg.expands
            return value
        if i + 1 < len(args):
            return args[i + 1]
    return None


ALONE = f"PR sections: write the file first, then run {APP} by itself with the file's full path, so its sections can be checked."


class Call:
    """One infinitary-change-axi command that may send pull request text."""

    def __init__(self, verb, args, folder, earlier):
        self.verb, self.args, self.folder, self.earlier = verb, args, folder, earlier

    def text(self, value, is_path):
        if value.expands:
            raise Stop(ALONE)
        if not is_path:
            return str(value)
        # An earlier command on the line may be what writes the file, which has not run yet.
        if self.earlier:
            raise Stop(ALONE)
        path = Path(os.path.expanduser(value.removeprefix("@")))
        if not path.is_absolute():
            if self.folder is None:
                raise Stop(ALONE)
            path = self.folder / path
        if not path.is_file():
            raise Stop(f"{ALONE}\nCannot read {path}.")
        return path.read_text(encoding="utf-8")

    def json(self, value, is_path):
        try:
            data = json.loads(self.text(value, is_path))
        except ValueError:
            raise Stop("PR sections: the story or input is not JSON. Pass a file as @ and its full path.")
        if not isinstance(data, dict):
            raise Stop("PR sections: the story or input is not a JSON object.")
        return data

    def input(self):
        """The whole call given as --input, or an empty object."""
        if (value := option(self.args, "--input")) is not None:
            return self.json(value, not value.lstrip().startswith(("{", "[")))
        if (value := option(self.args, "--input-file")) is not None:
            return self.json(value, True)
        return {}

    def sent(self):
        """The project text or body the command sends, or None when it sends neither."""
        whole = self.input()
        if self.verb == "open":
            if (value := option(self.args, "--body")) is not None:
                return self.text(value, False)
            if (value := option(self.args, "--body-file")) is not None:
                return self.text(value, True)
            return whole.get("body")

        story = whole.get("story")
        if (value := option(self.args, "--story")) is not None:
            story = self.json(value, value.startswith("@") or value.expands)
        elif (value := option(self.args, "--story-file")) is not None:
            story = self.json(value, True)
        if story is None:
            return None
        if not isinstance(story, dict):
            raise Stop("PR sections: the story is not a JSON object.")
        return story.get("projectText") or ""


def invocations(line, folder, earlier=False):
    """(program, arguments, folder, earlier) for each command the line runs.

    folder is None when only the shell could tell it; earlier says another
    command that could write a file runs first.
    """
    outer = []  # the folder to return to as each subshell closes
    for words in commands(line):
        if words == "(":
            outer.append(folder)
            continue
        if words == ")":
            folder = outer.pop()
            continue
        words = program(words)
        if not words:
            continue
        name, args = os.path.basename(words[0]), words[1:]
        if name in ("bash", "sh", "zsh", "eval"):
            if name == "eval":
                inner = " ".join(args)
            else:
                inner = next((args[i + 1] for i, a in enumerate(args[:-1]) if re.fullmatch(r"-\w*c", a)), None)
            if inner is not None:
                yield from invocations(inner, folder, earlier)
        if name == "cd":
            operands = [a for a in args if isinstance(a, Word) and (a == "-" or not a.startswith("-"))]
            target = operands[0] if operands else Word(str(Path.home()))
            path = Path(os.path.expanduser(target))
            unknown = target.expands or target == "-" or (folder is None and not path.is_absolute())
            folder = None if unknown else (folder or Path()) / path
            continue
        yield name, args, folder, earlier
        if not name.startswith("infinitary-"):
            earlier = True


def calls(line, cwd):
    """Every command on the line that prepares, opens or cards a pull request."""
    for name, args, folder, earlier in invocations(line, Path(cwd)):
        if name == APP and args[:1] and args[0] in ("prepare", "open", "merge-card") and "--help" not in args:
            yield Call(args[0], args[1:], folder, earlier)


def gh_words(args):
    """gh's arguments that are neither flags nor their values, and the repository flag's value."""
    plain, repo, rest = [], "", iter(args)
    for arg in rest:
        flag, value = None, ""
        if arg.startswith("--"):
            flag, equals, value = arg.partition("=")
            if flag in GH_VALUE_FLAGS and not equals:
                value = next(rest, "")
        elif arg.startswith("-") and len(arg) > 1:
            for at, short in enumerate(arg[1:], 1):
                if short in GH_VALUE_SHORTS:
                    flag = "--repo" if short == "R" else None
                    value = arg[at + 1 :].removeprefix("=") or next(rest, "")
                    break
        else:
            plain.append(arg)
        if flag == "--repo":
            repo = value
    return plain, repo


def find_merge(event):
    line = (event.get("tool_input") or {}).get("command") or ""
    try:
        found = [
            (*gh_words(args), folder)
            for name, args, folder, _ in invocations(line, Path(event.get("cwd") or os.getcwd()))
            if name == "gh" and "--help" not in args
        ]
    except ValueError as error:
        if not re.search(r"\bgh\b[^\n;&|]*\bpr\s+merge\b", line):
            return
        raise Stop(f"Merge blocked: the command line could not be read ({error}). Run `gh pr merge <number>` by itself.")
    found = [merge for merge in found if merge[0][:2] == ["pr", "merge"]]
    if len(found) > 1:
        raise Stop("Merge blocked: merge one pull request per command, so each one is checked.")
    if found:
        plain, repo, folder = found[0]
        pr = plain[2] if len(plain) > 2 else ""
        if folder is None and not repo and "://" not in pr:
            raise Stop("Merge blocked: name the repository with -R, since only the shell knows which folder this merges from.")
        print("merge", pr, repo, folder or "", sep="\n")


def check_call(event):
    if event.get("tool_name") not in ("Bash", APP_TOOL):
        return
    line = (event.get("tool_input") or {}).get("command") or ""
    if APP not in line:
        return
    cwd = event.get("cwd") or os.getcwd()
    try:
        found = list(calls(line, cwd))
    except ValueError as error:
        if not re.search(rf"{APP}['\"]?\s+(prepare|open|merge-card)\b", line):
            return
        raise Stop(f"{ALONE}\nThe command line could not be read: {error}.")
    for call in found:
        repository = option(call.args, "--repository")
        if repository is None:
            try:
                repository = call.input().get("repository")
            except (Stop, OSError):
                pass  # sent() reports an unreadable input, if this call is covered at all
        if repository is not None and "/" in repository:
            owner = owner_in(repository)
        elif repository is not None:
            owner = own_owner()  # a project named without its owner is checked
        else:
            # A folder with no remote of its own, such as a temp folder, leaves the call on cwd's repository.
            owner = origin_owner(call.folder) if call.folder and call.folder.is_dir() else None
            owner = owner or origin_owner(cwd)
        if owner != own_owner():
            continue
        text = call.sent()
        if text is None:
            continue
        if not isinstance(text, str):
            raise Stop("PR sections: the project text or body is not text.")
        where = "in the body" if call.verb == "open" else "in the story's projectText"
        require(text, f"{where}, then run this again.")


def check_pull(pull):
    # A bot writes its own description and cannot be asked to fill the template.
    if (pull.get("author") or {}).get("is_bot"):
        return
    parts = pull["url"].split("/")
    if parts[-4].lower() == own_owner():
        require(pull.get("body") or "", "in the pull request's description, then merge again.")


def main():
    try:
        mode, data = sys.argv[1], json.load(sys.stdin)
        {"call": check_call, "merge": find_merge, "pull": check_pull}[mode](data)
    except Stop as stop:
        print(stop, file=sys.stderr)
        sys.exit(2)
    except Exception as error:
        print(f"PR sections: the check failed, so the call is stopped: {type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
