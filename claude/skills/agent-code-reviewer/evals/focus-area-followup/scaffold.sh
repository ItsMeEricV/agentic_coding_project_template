#!/usr/bin/env bash
set -euo pipefail
python3 -I "$(dirname "${BASH_SOURCE[0]}")/../sample/build.py" --after-review 50
