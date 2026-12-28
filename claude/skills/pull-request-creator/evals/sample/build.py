"""Build the sample shop, on a branch with one change, in the current directory.

- docs: the change is in docs/ only, and is not committed.
- payments: one commit adds a retry around the Stripe call and a cron route that
  expires pending orders.

AGENTS.md declares two observability sources. A run can query neither: there is no
network, and no Axiom tool.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRANCHES = {"docs": "docs-rollback-steps", "payments": "orders-stripe-retry"}


def git(*args):
    subprocess.run(["git", *args], check=True, stdout=subprocess.DEVNULL)


def commit(message):
    git("add", "-A")
    git("-c", "user.name=Sample", "-c", "user.email=sample@example.com", "commit", "-qm", message)


def main():
    change = sys.argv[1]
    shutil.copytree(HERE / "app", Path.cwd(), dirs_exist_ok=True)
    # Kept under another name in this repo, so no agent takes it for real rules.
    Path("AGENTS.sample.md").rename("AGENTS.md")
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", "https://github.com/example/shop.git")
    commit("Orders API")
    git("switch", "-qc", BRANCHES[change])
    shutil.copytree(HERE / f"{change}-change", Path.cwd(), dirs_exist_ok=True)
    if change == "payments":
        commit("Retry Stripe and expire pending orders")


main()
