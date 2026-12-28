"""Build one made-up project, with its git history, in the current directory.

A case's scaffold.sh runs this in the run's empty workspace:

- habit-tracker: a merged commit, "(#61)", already fixed the missing date in the
  report. The wrong time and the missing join button are still there.
- widgetshop: each model call's cost is stored; the session page shows none of it.
- project-template: AGENTS.md has no Issues section, so the git remote is the tracker.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN_ROW = Path("web/src/app/my-plan/plan-row.tsx")
DATE_LINE = "      <span>{formatSessionDate(entry.startsAt, timeZone)}</span>\n"


def git(*args):
    subprocess.run(["git", *args], check=True, stdout=subprocess.DEVNULL)


def commit(message):
    git("add", "-A")
    git("-c", "user.name=Sample", "-c", "user.email=sample@example.com", "commit", "-qm", message)


def main():
    project = sys.argv[1]
    shutil.copytree(HERE / project, Path.cwd(), dirs_exist_ok=True)
    # Kept under another name in this repo, so no agent takes it for real rules.
    Path("AGENTS.sample.md").rename("AGENTS.md")
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", f"https://github.com/example/{project}.git")
    if project == "habit-tracker":
        fixed = PLAN_ROW.read_text()
        assert DATE_LINE in fixed
        PLAN_ROW.write_text(fixed.replace(DATE_LINE, ""))
        commit("Home and My Plan pages (#58)")
        PLAN_ROW.write_text(fixed)
        commit("Fix: My Plan rows show the session date (#61)")
    else:
        commit("Initial project")


main()
