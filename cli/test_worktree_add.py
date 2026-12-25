"""Tests for worktree-add.sh, run against a throwaway git repo."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "worktree-add.sh"
ENV_EXAMPLE = "WEB_PORT=3000\nSTUDIO_PORT=5555\nWORKTREE_DB=app_dev_main\nCOMPOSE_PROJECT_NAME=app-main\n"


class WorktreeAddTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve() / "with space"
        self.repo = self.parent / "main"
        self.repo.mkdir(parents=True)
        self._git("init", "-q")
        self._git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x")
        (self.repo / ".env.docker.example").write_text(ENV_EXAMPLE)

    def _git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def _add(self, name: str) -> tuple[int, int]:
        """Create a worktree and return its (WEB_PORT, STUDIO_PORT)."""
        subprocess.run([str(SCRIPT), name], cwd=self.repo, check=True, capture_output=True)
        lines = (self.parent / name / ".env.docker").read_text().splitlines()
        env = dict(line.split("=", 1) for line in lines)
        return int(env["WEB_PORT"]), int(env["STUDIO_PORT"])

    def test_ports_count_up_from_the_main_worktree(self) -> None:
        self.assertEqual(self._add("a"), (3001, 5556))
        self.assertEqual(self._add("b"), (3002, 5557))

    def test_adding_after_a_removal_does_not_reuse_a_live_port(self) -> None:
        self._add("a")
        b = self._add("b")
        self._git("worktree", "remove", "--force", "../a")
        c = self._add("c")
        self.assertEqual((b, c), ((3002, 5557), (3001, 5556)))

    def test_skips_ports_set_by_hand(self) -> None:
        (self.repo / ".env.docker").write_text('WEB_PORT="3001"\nSTUDIO_PORT=5557\n')
        self.assertEqual(self._add("a"), (3003, 5558))


if __name__ == "__main__":
    unittest.main()
