#!/usr/bin/env bash
# Test harness for coordinator-backend: copies it into a throwaway clone and
# runs it with a controlled environment.
#
# Run:  bash claude/skills/agent-swarm-coordinator/scripts/test-coordinator-backend.sh

set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
tmp=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$tmp"' EXIT

commit() { git -C "$1" -c user.email=t@t -c user.name=t commit -q --allow-empty -m "$2"; }
git init -q -b main "$tmp/origin"
commit "$tmp/origin" init
git clone -q "$tmp/origin" "$tmp/clone"
mkdir -p "$tmp/clone/skill/scripts"
cp "$here/coordinator-backend" "$tmp/clone/skill/scripts/"
ln -s "$tmp/clone/skill" "$tmp/link"   # skills are usually reached through a symlink

run() { env -i PATH="$PATH" HOME="$tmp" "$@" "$tmp/link/scripts/coordinator-backend"; }

fails=0
check() { # <desc> <output> <expected substring>
  if [[ $2 == *"$3"* ]]; then
    printf 'ok   %s\n' "$1"
  else
    printf 'FAIL %s (no "%s" in: %s)\n' "$1" "$3" "$2"
    fails=$((fails + 1))
  fi
}

refs="reference: $tmp/clone/skill/references"
out=$(run T3CODE_THREAD_ID=t SUPACODE_SOCKET_PATH=/s CMUX_WORKSPACE_ID=w)
check "T3 wins over inherited terminal variables" "$out" "backend: t3"
check "T3 reads t3.md" "$out" "$refs/t3.md"
out=$(run CMUX_WORKSPACE_ID=w)
check "cmux" "$out" "backend: cmux"
check "cmux reads tooling.md" "$out" "$refs/tooling.md"
check "supacode" "$(run SUPACODE_SOCKET_PATH=/s)" "backend: supacode"
out=$(run)
check "no variables" "$out" "backend: terminal"
[[ $out != *warning* ]]; check "current checkout has no warning" "$?" 0

commit "$tmp/origin" newer
check "behind origin/main warns" "$(run)" "1 commit(s) behind origin/main"
mv "$tmp/origin" "$tmp/gone"
check "failed fetch still reports, and says so" "$(run)" "fetch failed"

echo
if [ "$fails" -eq 0 ]; then
  echo "All cases passed."
else
  echo "$fails case(s) failed." >&2
  exit 1
fi
