#!/usr/bin/env bash
# Test harness for enforce-t3-backend.sh.
#
# Run:  bash hooks/test-enforce-t3-backend.sh
# Exits non-zero if any case fails.

set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
HOOK="$here/enforce-t3-backend.sh"

[ -x "$HOOK" ] || { echo "FATAL: hook not found or not executable: $HOOK" >&2; exit 1; }

fails=0
check() { # <desc> <thread id or empty> <json> <expected_exit>
  local desc=$1 thread=$2 json=$3 want=$4 got
  printf '%s' "$json" | T3CODE_THREAD_ID="$thread" bash "$HOOK" >/dev/null 2>&1
  got=$?
  if [ "$got" = "$want" ]; then
    printf 'ok   %s (exit %s)\n' "$desc" "$got"
  else
    printf 'FAIL %s (want %s, got %s)\n' "$desc" "$want" "$got"
    fails=$((fails + 1))
  fi
}
bash_case() { # <desc> <command> <expected_exit>
  check "$1" t1 "$(jq -n --arg c "$2" '{tool_name:"Bash", tool_input:{command:$c}}')" "$3"
}
tool_case() { # <desc> <thread> <tool> <expected_exit>
  check "$1" "$2" "$(jq -n --arg t "$3" '{tool_name:$t, tool_input:{}}')" "$4"
}

app=/Applications/supacode.app/Contents/Resources/bin/supacode

bash_case "supacode CLI -> block" "supacode tab new -w x" 2
bash_case "app-bundle path -> block" "$app worktree list" 2
bash_case "quoted app-bundle path -> block" "\"$app\" tab list" 2
bash_case "cmux after && -> block" "ls && cmux list-workspaces" 2
bash_case "env assignment prefix -> block" "CMUX_QUIET=1 cmux new-workspace --name a" 2
bash_case "command substitution -> block" 'WT=$(supacode repo worktree-new -r r)' 2
bash_case "substitution inside quotes -> block" 'echo "id: $(cmux identify)"' 2
bash_case "second line -> block" $'ls\ncmux send --workspace w hi' 2
bash_case "in a loop body -> block" 'for w in a b; do cmux read-screen --workspace $w; done' 2
bash_case "timeout wrapper -> block" "timeout 5 supacode socket" 2
bash_case "supacode deeplink -> block" "open 'supacode://worktree/x'" 2
bash_case "after a heredoc -> block" $'cat <<X > /tmp/a\nhi\nX\ncmux ping' 2

bash_case "command -v -> allow" "command -v cmux supacode" 0
bash_case "which -> allow" "which supacode" 0
bash_case "searching for the word -> allow" "rg -n 'cmux|supacode' docs" 0
bash_case "separator inside quotes -> allow" 'git commit -m "Fix: drop tabs; cmux stays (supacode too)"' 0
bash_case "heredoc body -> allow" $'cat > /tmp/h.md <<\'EOT\'\ncmux send hi\nsupacode tab new\nEOT' 0
bash_case "comment -> allow" "ls # then; cmux ping" 0
bash_case "path that only contains the name -> allow" "ls ~/.config/cmux" 0
bash_case "t3 CLI -> allow" "t3 thread show abc --json" 0

tool_case "CronCreate in T3 -> block" t1 CronCreate 2
tool_case "ListAgents in T3 -> block" t1 ListAgents 2
tool_case "SendMessage in T3 -> allow" t1 SendMessage 0
tool_case "ListAgents outside T3 -> allow" "" ListAgents 0
check "supacode outside T3 -> allow" "" \
  '{"tool_name":"Bash","tool_input":{"command":"supacode tab list"}}' 0

echo
if [ "$fails" -eq 0 ]; then
  echo "All cases passed."
else
  echo "$fails case(s) failed." >&2
  exit 1
fi
