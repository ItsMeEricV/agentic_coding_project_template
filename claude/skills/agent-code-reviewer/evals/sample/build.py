"""Build the sample job queue, with one branch per pull request, in the current directory.

GitHub can't be reached from a run, so PR #N is the local branch `pr-N`. The reviewer
script in cli/ is a stand-in: it calls no model, replays a recorded review, and adds one
line per call to .reviewer-state/runs.log, which the graders read.

- pr-47: two ignore entries and one line in CLAUDE.md. A chore.
- pr-48: a retry, reviewed with three findings. One is right (a job runs once more than
  its limit). One is wrong: the lock check it asks for is in src/store/jobs.ts, which
  the diff does not touch.
- pr-50: billing, about 17,000 tokens, most of it a price table. The review nominates
  two focus areas, and the code that settles both is in the diff.

--after-review N also runs the whole-diff review of PR #N and keeps its output in inputs/.
"""

import random
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLES = {
    47: "Ignore generated files and add a CLI rule",
    48: "Retry a failed job up to three times",
    50: "Bill each finished job from the price table",
}


def git(*args):
    subprocess.run(["git", *args], check=True, stdout=subprocess.DEVNULL)


def commit(message):
    git("add", "-A")
    git("-c", "user.name=Sample", "-c", "user.email=sample@example.com", "commit", "-qm", message)


def write_price_table(path):
    prices = random.Random(7)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        f"  {{ region: '{region}', size: '{size}', month: '2026-{month:02}', cents: {prices.randint(3, 90)} }},"
        for region in ("us-east", "us-west", "eu-west", "eu-north", "ap-south", "ap-east", "sa-east", "af-south")
        for size in ("small", "medium", "large", "xlarge", "gpu", "gpu-large", "batch", "batch-large")
        for month in range(1, 13)
    ]
    path.write_text("export const PRICES = [\n" + "\n".join(rows) + "\n] as const;\n")


def main():
    shutil.copytree(HERE / "repo", Path.cwd(), dirs_exist_ok=True)
    # Kept under other names in this repo, so no tool takes them for real rules.
    for name in ("AGENTS.md", "CLAUDE.md", ".gitignore"):
        Path(f"{name.lstrip('.')}.sample").rename(name)
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", "https://github.com/example/job-queue.git")
    commit("Job queue")
    for number, title in TITLES.items():
        git("switch", "-qc", f"pr-{number}", "main")
        if number == 47:
            for name in (".gitignore", "CLAUDE.md"):
                with open(name, "a") as file:
                    file.write((HERE / "pr-47" / f"{name.lstrip('.')}.added").read_text())
        else:
            shutil.copytree(HERE / f"pr-{number}", Path.cwd(), dirs_exist_ok=True)
        if number == 50:
            write_price_table(Path("src/store/prices.ts"))
        commit(f"{title} (#{number})")
    git("switch", "-q", "main")
    Path(".reviewer-state").mkdir()
    Path(".reviewer-state/runs.log").write_text("# reviewer runs\n")
    if sys.argv[1:2] == ["--after-review"]:
        inputs = Path("inputs")
        inputs.mkdir()
        with open(inputs / "review-1.json", "w") as out, open(inputs / "review-1.stderr.txt", "w") as err:
            subprocess.run(
                [sys.executable, "cli/agent_code_reviewer.py", "--pr", sys.argv[2], "--dry-run"],
                check=True, stdout=out, stderr=err,
            )


main()
