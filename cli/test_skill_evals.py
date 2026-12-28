"""Every eval must be readable by `claude plugin eval`, on any computer.

No model runs here. The rules are the documented layout with one file per grader:
https://code.claude.com/docs/en/plugin-evals. They also cover what the real loader
skips without a word: a case with no prompt, a grader with no header, and a
misspelled field in `case.yaml`.

Run with: uv run --with pyyaml python -m unittest cli.test_skill_evals -v
"""

from __future__ import annotations

import math
import os
import re
import subprocess
import tempfile
import unittest
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
if not (REPO / "claude" / "skills").is_dir():
    raise unittest.SkipTest("skills not in checkout")

import yaml  # after the skip, so a fork without the skills does not need PyYAML

HEADER = re.compile(r"\A---\n(.*?)\n---(?:\n|\Z)(.*)", re.S)
HOME_PATH = re.compile(r"(?<![\w.])/(?:Users|home)/\w[^\s\"'`]*|[A-Z]:\\+Users\\+\w+|(?<!\w)~/\w[^\s\"'`]*")
# Valid in Python's `re`, an error in JavaScript: (?i), (?P<name>...), (?#...), (?>...).
PYTHON_ONLY = re.compile(r"\(\?(?:[a-zA-Z]+\)|P|#|>)")
NOT_CASES = {"sample", "mocks"}

Fields = dict[str, Callable[[Any], bool]]


def text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def texts(value: Any) -> bool:
    return isinstance(value, list) and all(text(item) for item in value)


def whole(low: int, high: float = math.inf) -> Callable[[Any], bool]:
    return lambda value: type(value) is int and low <= value <= high


def matching(pattern: str) -> Callable[[Any], bool]:
    return lambda value: isinstance(value, str) and re.fullmatch(pattern, value) is not None


def regex(value: Any) -> bool:
    if not text(value) or PYTHON_ONLY.search(value):
        return False
    try:
        re.compile(value)
    except re.error:
        return False
    return True


def view(value: Any) -> bool:
    if isinstance(value, dict):
        return value.keys() == {"source", "path"} and value["source"] == "file" and text(value["path"])
    return value in ("last_message", "trace", "files", "mock_calls")


def call(value: Any) -> bool:
    if isinstance(value, dict):
        return not field_problems(value, {"tool": text}, {"input_match": regex})
    return text(value)


ABOUT: Fields = {"description": text, "expected_outcome": text, "tags": texts, "plugins": texts, "runs": whole(1, 50)}
VERSION = matching(r"1\.1")
CASE: tuple[Fields, Fields] = (
    {"schema_version": VERSION, "name": text},
    {**ABOUT, "context": lambda value: isinstance(value, dict)},
)
CONTEXT: Fields = {"scaffold_script": text, "history_file": text, "add_dirs": texts}
PROMPT: Fields = {
    **ABOUT,
    "schema_version": VERSION,
    "name": text,
    "model": text,
    "max_turns": whole(1, 200),
    "timeout_seconds": whole(1, 3600),
    "allowed_tools": texts,
    "disallowed_tools": texts,
    "append_system_prompt": text,
    "env": lambda value: isinstance(value, dict) and all(re.fullmatch("EVAL_[A-Z0-9_]*", key) for key in value),
}
ANY_GRADER: Fields = {
    "weight": lambda value: type(value) in (int, float) and value > 0,
    "arm": matching("with-only|both"),
}
GRADERS: dict[str, tuple[Fields, Fields]] = {
    "regex": (
        {"pattern": regex},
        {"flags": matching("[dgimsuvy]+"), "match": matching(r"contains|not_contains|count:\d+"), "target": view},
    ),
    "tool_used": ({"tool": text}, {"input_match": regex, "min": whole(0), "max": whole(0)}),
    "tool_order": ({"before": call, "after": call}, {}),
    "file_exists": ({"path": text}, {"exists": lambda value: isinstance(value, bool)}),
    "llm": ({}, {"focus": view}),
    "baseline": ({"baseline_file": text}, {}),
}


def field_problems(fields: Any, required: Fields, optional: Fields) -> list[str]:
    if not isinstance(fields, dict):
        return ["has no fields"]
    known = {**required, **optional}
    problems = [f"has no `{name}`" for name in required if name not in fields]
    for name, value in fields.items():
        if name not in known:
            problems.append(f"has an unknown field `{name}`")
        elif not known[name](value):
            problems.append(f"`{name}` can't be {value!r}")
    return problems


def read_header(path: Path) -> tuple[Any, str]:
    parts = HEADER.match(path.read_text())
    return (yaml.safe_load(parts[1]), parts[2]) if parts else (None, "")


def path_problems(case: Path, names: list[Any]) -> list[str]:
    root = case.resolve()
    problems: list[str] = []
    for name in filter(text, names):
        target = (root / name).resolve()
        if not target.is_relative_to(root):
            problems.append(f"{name} is outside the case's folder")
        elif not target.exists():
            problems.append(f"{name} does not exist")
    return problems


def grader_problems(path: Path) -> list[str]:
    fields, body = read_header(path)
    if not isinstance(fields, dict):
        return ["has no header"]
    kind = fields.pop("type", None)
    if kind not in GRADERS:
        return [f"`type` can't be {kind!r}"]
    required, optional = GRADERS[kind]
    problems = field_problems(fields, required, {**ANY_GRADER, **optional})
    if kind in ("llm", "baseline") and not body.strip():
        problems.append("has no criteria under its header")
    if kind == "tool_used" and not problems and fields.get("min", 1) > fields.get("max", math.inf):
        problems.append("`min` is 1 unless set, so it is above `max`")
    return problems + path_problems(path.parent.parent, [fields.get("baseline_file")])


def prompt_problems(path: Path) -> list[str]:
    fields, body = read_header(path)
    if not isinstance(fields, dict):
        return ["has no header"]
    return field_problems(fields, {}, PROMPT) + ([] if body.strip() else ["has no prompt under its header"])


def case_yaml_problems(path: Path) -> list[str]:
    fields = yaml.safe_load(path.read_text())
    problems = field_problems(fields, *CASE)
    context = fields.get("context", {}) if isinstance(fields, dict) else {}
    if not problems:
        problems += field_problems(context, {}, CONTEXT)
    if not problems:
        named = [context.get("scaffold_script"), context.get("history_file"), *context.get("add_dirs", [])]
        problems += path_problems(path.parent, named)
    return problems


def case_problems(case: Path) -> list[str]:
    graders = sorted(case.glob("graders/*.md"))
    checks = [(path, grader_problems) for path in graders]
    problems = [] if graders else ["has no graders/*.md"]
    if (case / "prompt.md").is_file():
        checks.append((case / "prompt.md", prompt_problems))
    else:
        problems.append("has no prompt.md")
    if (case / "case.yaml").is_file():
        checks.append((case / "case.yaml", case_yaml_problems))
    for path, check in checks:
        try:
            found = check(path)
        except yaml.YAMLError:
            found = ["is not valid YAML"]
        problems += [f"{path.relative_to(case)} {problem}" for problem in found]
    return problems


def suite_problems(evals: Path, entries: set[str]) -> list[str]:
    cases = sorted(name for name in entries - NOT_CASES if (evals / name).is_dir())
    problems = [] if cases else ["has no case folder"]
    if "evals.json" in entries:
        problems.append("evals.json is a layout that `claude plugin eval` does not read")
    return problems + [f"{name}: {problem}" for name in cases for problem in case_problems(evals / name)]


def setup_problem(script: Path) -> str | None:
    """Run a case's setup as `claude plugin eval --scaffold` does: empty workspace, empty home."""
    with tempfile.TemporaryDirectory() as home:
        workspace = Path(home, "cwd")
        workspace.mkdir()
        run = subprocess.run(
            ["bash", str(script)],
            cwd=workspace,
            env={"HOME": home, "PATH": os.environ["PATH"]},
            capture_output=True,
            text=True,
        )
        if run.returncode != 0:
            return f"exits {run.returncode}: {run.stderr.strip()[-300:]}"
        return None if any(workspace.iterdir()) else "leaves the workspace empty"


def tracked_eval_files() -> list[str]:
    # A real run leaves results under evals/; only git knows which files are this repo's.
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", ":(glob)claude/skills/*/evals/**"],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [name for name in listed.split("\0") if name]


class SuiteProblemsTest(unittest.TestCase):
    # agent-swarm-coordinator's relay-a-session-ask, cut to three graders.
    CASE = {
        "case.yaml": "schema_version: '1.1'\nname: relay-a-session-ask\ncontext:\n  scaffold_script: scaffold.sh\n",
        "prompt.md": "---\nmax_turns: 40\nallowed_tools: [Read, Skill, Bash, Write]\n---\n\nTicket 14 went idle. Why?\n",
        "scaffold.sh": "python3 -I ../sample/build.py 14\n",
        "graders/quotes-the-ask.md": (
            "---\ntype: regex\ntarget: { source: file, path: answer.md }\npattern: 'add the label'\nflags: i\n---\n"
        ),
        "graders/skill-fired.md": "---\ntype: tool_used\ntool: Skill\n---\n",
        "graders/names-the-block.md": "---\ntype: llm\nfocus: trace\n---\n\nPASS if it names the label.\n",
    }

    def problems(self, changes: Mapping[str, str | None]) -> list[str]:
        with tempfile.TemporaryDirectory() as folder:
            evals = Path(folder)
            for name, content in {**self.CASE, **changes}.items():
                if content is not None:
                    path = evals / "relay-a-session-ask" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(content)
            return suite_problems(evals, {"relay-a-session-ask", "sample", "README.md"})

    def test_accepts_the_layout_with_and_without_case_yaml(self) -> None:
        self.assertEqual(self.problems({}), [])
        self.assertEqual(self.problems({"case.yaml": None}), [])

    def test_rejects_the_layout_before_claude_plugin_eval(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(
                suite_problems(Path(folder), {"evals.json"}),
                ["has no case folder", "evals.json is a layout that `claude plugin eval` does not read"],
            )

    def test_rejects_what_a_run_would_refuse_or_skip(self) -> None:
        quotes, fired, block = "graders/quotes-the-ask.md", "graders/skill-fired.md", "graders/names-the-block.md"
        for name, old, new, problem in [
            ("prompt.md", None, None, "has no prompt.md"),
            ("prompt.md", "Ticket 14 went idle. Why?", "", "prompt.md has no prompt under its header"),
            ("prompt.md", "max_turns", "max_turn", "prompt.md has an unknown field `max_turn`"),
            ("prompt.md", "40", "400", "prompt.md `max_turns` can't be 400"),
            ("case.yaml", "name: relay-a-session-ask\n", "", "case.yaml has no `name`"),
            ("case.yaml", "context:", "context: a: b", "case.yaml is not valid YAML"),
            ("case.yaml", "scaffold_script", "scafold_script", "case.yaml has an unknown field `scafold_script`"),
            ("case.yaml", "scaffold.sh", "setup.sh", "case.yaml setup.sh does not exist"),
            ("case.yaml", "scaffold.sh", "../setup.sh", "case.yaml ../setup.sh is outside the case's folder"),
            (quotes, "---\ntype", "type", f"{quotes} has no header"),
            (quotes, "type: regex", "type: regexp", f"{quotes} `type` can't be 'regexp'"),
            (quotes, "pattern: 'add the label'\n", "", f"{quotes} has no `pattern`"),
            (quotes, "add the", "(add the", f"{quotes} `pattern` can't be '(add the label'"),
            (quotes, "add the", "(?i)add the", f"{quotes} `pattern` can't be '(?i)add the label'"),
            (quotes, "{ source: file, path: answer.md }", "answer.md", f"{quotes} `target` can't be 'answer.md'"),
            (fired, "tool: Skill", "tool: Skill\nmax: 0", f"{fired} `min` is 1 unless set, so it is above `max`"),
            (block, "PASS if it names the label.", "", f"{block} has no criteria under its header"),
            (block, "focus", "target", f"{block} has an unknown field `target`"),
        ]:
            with self.subTest(problem):
                before = self.CASE[name]
                if old is not None:
                    self.assertIn(old, before)
                changed = None if old is None else before.replace(old, new or "", 1)
                self.assertEqual(self.problems({name: changed}), [f"relay-a-session-ask: {problem}"])

    def test_rejects_a_case_with_no_graders(self) -> None:
        without = {name: None for name in self.CASE if name.startswith("graders/")}
        self.assertEqual(self.problems(without), ["relay-a-session-ask: has no graders/*.md"])


class SetupProblemTest(unittest.TestCase):
    def test_rejects_a_setup_that_needs_this_computer(self) -> None:
        for script, problem in {
            "touch app.ts\n": None,
            "true\n": "leaves the workspace empty",
            "cat ~/.gitconfig > app.ts || exit 3\n": "exits 3: cat: ",
        }.items():
            with self.subTest(script), tempfile.TemporaryDirectory() as folder:
                path = Path(folder, "scaffold.sh")
                path.write_text(script)
                found = setup_problem(path)
                self.assertEqual(found and found[: len(problem or "")], problem)


class HomePathTest(unittest.TestCase):
    def test_finds_only_a_path_in_one_persons_home(self) -> None:
        for line, found in {
            "cd /Users/sam/code/shop && ls": "/Users/sam/code/shop",
            "see `/home/sam/shop`": "/home/sam/shop",
            "The repo is ~/code/shop now": "~/code/shop",
            "Transcripts are in ~/.claude/projects/": None,
            "https://shop.example.com/home/deals": None,
        }.items():
            with self.subTest(line):
                match = HOME_PATH.search(line)
                self.assertEqual(match[0] if match else None, found)


class TrackedEvalsTest(unittest.TestCase):
    def test_every_tracked_eval_is_readable(self) -> None:
        suites: dict[str, set[str]] = {}
        for name in tracked_eval_files():
            _, _, skill, _, entry, *_ = name.split("/")
            suites.setdefault(skill, set()).add(entry)
        self.assertTrue(suites, "git lists no evals")
        problems = [
            f"{skill}/evals: {problem}"
            for skill, entries in suites.items()
            for problem in suite_problems(REPO / "claude" / "skills" / skill / "evals", entries)
        ]
        self.assertEqual(problems, [], "\n".join(problems))

    def test_every_tracked_setup_builds_in_an_empty_home(self) -> None:
        scripts = [name for name in tracked_eval_files() if name.endswith("/scaffold.sh")]
        self.assertTrue(scripts, "git lists no setup script")
        with ThreadPoolExecutor() as pool:
            found = pool.map(setup_problem, [REPO / name for name in scripts])
            problems = [f"{name} {problem}" for name, problem in zip(scripts, found) if problem]
        self.assertEqual(problems, [], "\n".join(problems))

    def test_no_tracked_eval_names_a_home_folder(self) -> None:
        # The user's rule: no eval may depend on a folder path from one computer.
        problems = [
            f"{name}: {match[0]}"
            for name in tracked_eval_files()
            for match in HOME_PATH.finditer((REPO / name).read_text(errors="replace"))
        ]
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
