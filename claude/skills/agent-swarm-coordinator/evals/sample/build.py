"""Build Acme, a made-up web app with ticket sessions, in the current directory.

    build.py [--sweep] [--handoff N] [ticket ...]

Each ticket named gets what a real session leaves behind, from tickets.json: a sibling
worktree on its own branch, a status file in .handoffs/status/, and a transcript under
~/.claude/projects/. A status file is short and can mislead; the transcript has the facts.

--sweep adds worktrees under .claude/worktrees/ and an old ticket's, in every state a
sweep meets: landed, landed by cherry-pick, landed but dirty, and with unmerged commits.
--handoff N puts ticket N's handoff in .handoffs/wave1/.

`origin` is a bare repository beside the workspace. No session has a process.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = Path.cwd().resolve()
PROJECTS = Path.home() / ".claude" / "projects"


def git(*args, at=MAIN):
    subprocess.run(["git", "-C", str(at), *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def commit(message, files, at=MAIN):
    for name, text in files.items():
        path = at / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git("add", "-A", at=at)
    git("-c", "user.name=Sample", "-c", "user.email=sample@example.com", "commit", "-qm", message, at=at)


def transcript(worktree, talk, quiet_minutes):
    folder = PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", str(worktree))
    folder.mkdir(parents=True)
    last = time.time() - quiet_minutes * 60
    lines = []
    for index, (role, *said) in enumerate(talk):
        if role == "tool":
            role, content = "assistant", [{"type": "tool_use", "id": f"toolu_{index}", "name": said[0], "input": said[1]}]
        else:
            content = [{"type": "text", "text": said[0]}]
        when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(last - 60 * (len(talk) - 1 - index)))
        lines.append({"type": role, "timestamp": when, "cwd": str(worktree), "message": {"role": role, "content": content}})
    path = folder / "session.jsonl"
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))
    os.utime(path, (last, last))


def add_session(number, ticket):
    worktree = MAIN.parent / f"acme-{ticket['topic']}"
    branch = f"dev-{ticket['topic']}"
    git("worktree", "add", "-b", branch, str(worktree), "main")
    commit(f"T{number}: {ticket['topic']}", ticket["files"], at=worktree)
    git("push", "-q", "origin", branch, at=worktree)
    status = MAIN / ".handoffs" / "status" / f"{number}.md"
    status.parent.mkdir(parents=True, exist_ok=True)
    status.write_text(f"# T{number} {ticket['topic']}\n\nstate: {ticket['state']}\nlast: {ticket['note']}\nworktree: {worktree}\n")
    transcript(worktree, ticket["talk"], ticket["quiet_minutes"])


def add_sweep():
    inside = MAIN / ".claude" / "worktrees"
    for path, branch, commits in (
        (inside / "agent-a1", "task-csv-header", 1),
        (inside / "agent-b2", "task-date-format", 1),
        (inside / "agent-c3", "task-bulk-delete", 2),
        (inside / "agent-d4", "task-empty-state", 1),
        (MAIN.parent / "acme-saved-views", "dev-saved-views", 1),
    ):
        git("worktree", "add", "-b", branch, str(path), "main")
        for index in range(commits):
            commit(f"{branch}: part {index + 1}", {f"src/lib/{branch}-{index + 1}.ts": f"export const part = {index + 1};\n"}, at=path)
    identity = ("-c", "user.name=Sample", "-c", "user.email=sample@example.com")
    for branch in ("task-csv-header", "task-date-format"):
        git(*identity, "merge", "-q", "--no-ff", "--no-edit", branch)
    for branch in ("task-empty-state", "dev-saved-views"):
        git(*identity, "cherry-pick", branch)
    (inside / "agent-b2" / "src/lib/notes.ts").write_text("export const note = 'half done';\n")
    git("push", "-q", "origin", "main")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--handoff")
    parser.add_argument("tickets", nargs="*")
    args = parser.parse_args()
    if PROJECTS.exists():
        sys.exit(f"{PROJECTS} exists: this writes sample transcripts there, so it only runs with an empty HOME.")

    shutil.copytree(HERE / "acme", MAIN, dirs_exist_ok=True)
    # Kept under other names in this repo, so no tool takes them for real rules.
    (MAIN / "AGENTS.sample.md").rename(MAIN / "AGENTS.md")
    (MAIN / "gitignore.sample").rename(MAIN / ".gitignore")
    handoffs = MAIN / ".handoffs" / "wave1"
    handoffs.mkdir(parents=True)
    for path in (MAIN / "handoffs").iterdir():
        if path.stem == f"handoff-ticket-{args.handoff}":
            path.rename(handoffs / path.name)
    shutil.rmtree(MAIN / "handoffs")

    origin = MAIN.parent / "acme-origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", str(origin))
    commit("Acme", {})
    git("push", "-q", "-u", "origin", "main")

    tickets = json.loads((HERE / "tickets.json").read_text())
    for number in args.tickets:
        add_session(number, tickets[number])
    if args.sweep:
        add_sweep()


main()
