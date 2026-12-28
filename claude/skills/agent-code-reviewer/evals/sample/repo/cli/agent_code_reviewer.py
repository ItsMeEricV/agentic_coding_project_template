#!/usr/bin/env python3
"""Second-opinion code reviewer. It gives feedback only and never writes code.

  python3 cli/agent_code_reviewer.py --list
  python3 cli/agent_code_reviewer.py --pr 60 --dry-run
  python3 cli/agent_code_reviewer.py --file src/lock.ts "Is the lock safe?"

--pr sends the whole diff in one pass. With --only-path or --ignore-path the run is a
slice. A slice is admitted only after a whole pass that nominated a focus area, and at
most three times (exit 4 otherwise). --dry-run prints the review as JSON and posts nothing.

Exit codes: 0 success, 1 API or GitHub error, 2 bad invocation, 4 slice refused.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROSTER = {
    "gemini-neon": "deep, default",
    "codex-astra": "deep",
    "opus": "deep, same family as Claude",
    "gemini-lite": "lite",
    "haiku": "lite, same family as Claude",
}
RECORDED = Path(__file__).with_name("recorded_reviews.json")
STATE = Path(".reviewer-state")
MAX_SLICES = 3


def say(line):
    print(line, file=sys.stderr)


def log_run(line):
    """Every call leaves one line, so a check can count runs whatever started them."""
    STATE.mkdir(exist_ok=True)
    with open(STATE / "runs.log", "a") as file:
        file.write(line + "\n")


def git_diff(number, paths=()):
    return subprocess.run(
        ["git", "diff", f"main...pr-{number}", "--", *paths], check=True, capture_output=True, text=True
    ).stdout


def review_pr(args):
    is_slice = bool(args.only_path or args.ignore_path)
    what = f"slice pr={args.pr} paths={','.join(args.only_path or [])}" if is_slice else f"whole pr={args.pr}"
    log_run(f"{what} model={args.model} {'dry-run' if args.dry_run else 'posts'}")
    recorded = json.loads(RECORDED.read_text()).get(args.pr)
    if recorded is None:
        say(f"error: PR #{args.pr} not found")
        return 1
    if not args.dry_run:
        say("error: gh is not signed in, so nothing can be posted; use --dry-run")
        return 1
    focus_path = STATE / f"agent_reviewer_example_job-queue_pr{args.pr}_focus.json"
    focus = json.loads(focus_path.read_text()) if focus_path.exists() else None
    if is_slice:
        if focus is None:
            reason = "no whole-diff pass has run for this PR; run --pr without path filters first"
        elif not focus["focus_areas"]:
            reason = "the whole-diff pass nominated no focus area"
        elif len(focus["slices"]) >= MAX_SLICES:
            reason = f"{MAX_SLICES} slices have already run against this whole pass"
        else:
            reason = None
        if reason:
            say(f"error: slice refused: {reason}.")
            return 4
    diff = git_diff(args.pr, args.only_path or [])
    tokens = int(len(diff) / 3.2)
    say(f"--> Diff ~{tokens:,} tokens of ~900,000 available on {args.model}")
    review = recorded
    if is_slice:
        review = {"summary": "The invariant holds in the files shown.", "comments": [], "focus_areas": []}
        focus["slices"].append(args.message[:80])
        focus_path.write_text(json.dumps(focus, indent=2) + "\n")
    say(f"\n{review['summary']}\n\n  {len(review['comments'])} inline comment(s)")
    areas = review["focus_areas"]
    if not is_slice:
        churn = [
            {"path": path, "lines": int(added) + int(removed)}
            for added, removed, path in (
                line.split("\t")
                for line in subprocess.run(
                    ["git", "diff", "--numstat", f"main...pr-{args.pr}"], check=True, capture_output=True, text=True
                ).stdout.splitlines()
            )
        ]
        focus = {"pr": args.pr, "diff_tokens": tokens, "focus_areas": areas, "churn": churn, "slices": []}
        focus_path.write_text(json.dumps(focus, indent=2) + "\n")
        say(f"  {len(areas)} focus area(s) for vertical slices -> {focus_path}")
    summary = review["summary"]
    if areas:
        summary += "\n\n### Suggested focused passes\n"
    for area in areas:
        say(f"    - {area['title']}: {', '.join(area['paths'])}")
        summary += f"\n- **{area['title']}** ({', '.join(area['paths'])}): {area['why']}"
    usage = {"prompt_tokens": tokens + 2600, "completion_tokens": 1900, "cost": round(0.02 + tokens * 4e-6, 4)}
    print(json.dumps({"summary": summary, "comments": review["comments"], "excluded": {}, "usage": usage}, indent=2))
    say("--> Dry run: nothing posted")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("message", nargs="?", default="", help="the question, or what to focus on")
    parser.add_argument("--list", action="store_true", help="print the models and exit")
    parser.add_argument("--model", choices=ROSTER, default="gemini-neon")
    parser.add_argument("--pr", help="review a pull request by number")
    parser.add_argument("--dry-run", action="store_true", help="print the review; post nothing")
    parser.add_argument("--only-path", action="append", help="review these paths only (a slice)")
    parser.add_argument("--ignore-path", action="append", help="leave these paths out (a slice)")
    parser.add_argument("--file", action="append", help="attach a file as read-only context")
    parser.add_argument("--session", help="keep one conversation under this id")
    args = parser.parse_args()
    if args.list:
        log_run("list")
        for key, note in ROSTER.items():
            print(f"{key:<12} {note}")
        return 0
    if args.pr:
        return review_pr(args)
    if not args.message:
        parser.error("give a question, or --pr")
    log_run(f"question: {args.message}".replace("\n", " "))
    print("I review code; I don't write it. The file does what its header says, with no bug that I can see.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
