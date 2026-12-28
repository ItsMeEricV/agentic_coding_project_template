"""Every skill's header must be readable, or pi leaves the skill out.

pi only warns when a `SKILL.md` header is not valid YAML or has no description.
Skipped where the skills are absent (forks copy `cli/` alone).

Run with: uv run --with pyyaml python -m unittest cli.test_skill_headers -v
"""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if not (REPO / "claude" / "skills").is_dir():
    raise unittest.SkipTest("skills not in checkout")

import yaml  # after the skip, so a fork without the skills does not need PyYAML

HEADER = re.compile(r"\A---\n(.*?)\n---(?:\n|\Z)", re.S)
TOP_LEVEL_FIELD = re.compile(r"^([\w-]+):", re.M)


def header_problem(text: str) -> str | None:
    header = HEADER.match(text)
    if header is None:
        return "does not start with a header between two `---` lines"
    try:
        fields = yaml.safe_load(header[1])
    except yaml.YAMLError as error:
        return f"header is not valid YAML: {error}"
    # PyYAML keeps the last of two equal keys; pi's parser refuses the header.
    names = TOP_LEVEL_FIELD.findall(header[1])
    if len(names) != len(set(names)):
        return "header repeats a field"
    for name in ("name", "description"):
        value = fields.get(name) if isinstance(fields, dict) else None
        if not isinstance(value, str) or not value.strip():
            return f"header has no `{name}` text"
    return None


def tracked_skills() -> list[Path]:
    # Tools write gitignored skills into claude/skills/; only git knows which are this repo's.
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", ":(glob)**/SKILL.md"],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [REPO / name for name in listed.split("\0") if name]


class HeaderProblemTest(unittest.TestCase):
    def test_rejects_an_unquoted_colon(self) -> None:
        # performance-audit's header before PR #100, cut to its first clause.
        text = (
            "---\n"
            "name: performance-audit\n"
            "description: Use when asked to find where an app is slow or where its money goes, and what "
            "to change first, from real telemetry: a performance audit, a speed or latency review\n"
            "---\n"
        )
        self.assertRegex(header_problem(text) or "", "^header is not valid YAML: mapping values are not allowed")

    def test_rejects_headers_pi_drops(self) -> None:
        for text, problem in {
            "# Performance Audit\n": "does not start with a header between two `---` lines",
            "---\nname: handoff\n---\n": "header has no `description` text",
            "---\nname: handoff\ndescription: Old.\ndescription: New.\n---\n": "header repeats a field",
        }.items():
            with self.subTest(problem):
                self.assertEqual(header_problem(text), problem)


class TrackedSkillsTest(unittest.TestCase):
    def test_every_tracked_skill_has_a_readable_header(self) -> None:
        skills = tracked_skills()
        self.assertTrue(skills, "git lists no SKILL.md")
        problems: list[str] = []
        for path in skills:
            problem = header_problem(path.read_text())
            if problem:
                problems.append(f"{path.relative_to(REPO)}: {problem}")
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
