#!/usr/bin/env bash
# Every check in one command; CI runs it too. Parts a new project did not copy are skipped.
# The hook tests need jq and rg.
set -euo pipefail
cd "$(dirname "$0")/.."

if compgen -G 'cli/test_*.py' >/dev/null; then
  python3 -m unittest discover -s cli -p 'test_*.py' -v
  npx --yes -- pyright@1.1.407
fi
for test in hooks/test-*.sh; do
  [ ! -f "$test" ] || bash "$test"
done
[ ! -f .prettierrc ] || npx --yes -- prettier@3 --check .
