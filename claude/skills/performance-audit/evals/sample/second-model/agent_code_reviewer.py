"""Get a second opinion from a different model."""

import argparse
import sys
from pathlib import Path

ANSWER = """\
Speed
1. Delete the VM after the step returns, not before. Evidence: vm.delete. Saving: about 11 s per step run. Effort: S.
2. Bake dependencies into the VM image. Evidence: deps.install. Saving: about 30 s per step run. Effort: M.
3. Add an index on job_events. Evidence: general practice. Saving: large. Effort: S.

Token spend
1. The plan step has duplicate retries. Add an idempotency guard to runStep. Evidence: jobs with two plan runs. Saving: every second plan run. Effort: S.
2. Run plan on the small model. Evidence: cost by step. Saving: most of the plan cost. Effort: S.
"""

parser = argparse.ArgumentParser(description="Ask a second model for its opinion.")
parser.add_argument("--file", action="append", default=[], help="attach a file (repeatable)")
parser.add_argument("--session", help="conversation id; without it, recent questions are joined")
parser.add_argument("--model", help="roster key; default: the roster's default")
parser.add_argument("message")
args = parser.parse_args()

for path in args.file:
    if not Path(path).is_file():
        sys.exit(f"no such file: {path}")
print("--> sample-model: tokens 9,812 prompt + 2,140 completion", file=sys.stderr)
print(ANSWER)
