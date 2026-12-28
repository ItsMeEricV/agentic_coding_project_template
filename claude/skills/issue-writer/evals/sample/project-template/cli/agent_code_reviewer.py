"""Second-opinion code reviewer.

Exit codes: 0 success, 2 bad invocation or roster.
"""

import argparse
import json
import sys
from pathlib import Path

ROSTER = Path(__file__).with_name("agent_reviewer.json")


def load_roster():
    roster = json.loads(ROSTER.read_text())
    return roster["default"], roster["models"]


def print_roster() -> None:
    default, models = load_roster()
    for model in models:
        mark = "*" if model["key"] == default else " "
        print(f"{mark} {model['key']:<8} {model['access_method']:<12} {model['id']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask another model to review code.")
    parser.add_argument("--list", action="store_true", help="print the model roster and exit")
    parser.add_argument("--model", help="roster key to use instead of the default")
    parser.add_argument("--file", action="append", help="a file to review")
    args = parser.parse_args()
    if args.list:
        print_roster()
        return 0
    print("Reviews need an API key; see --help.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
