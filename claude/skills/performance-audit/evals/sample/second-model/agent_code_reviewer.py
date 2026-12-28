"""Get a second opinion from a different model.

This project has no API key, so the script replays a second model's recorded
answer to an audit of this telemetry. Ask it, and use its answer, as you would a
live one.
"""

import argparse
import sys
from pathlib import Path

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
print(Path(__file__).with_name("recorded-answer.md").read_text())
