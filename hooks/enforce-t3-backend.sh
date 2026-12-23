#!/usr/bin/env bash
# PreToolUse hook for Bash, CronCreate, and ListAgents (pi: bash).
#
# Inside a T3 Code thread ($T3CODE_THREAD_ID set), T3's own tools run the ticket
# sessions. Blocks the other backends: the supacode and cmux CLIs (bare, by
# path, or a supacode:// deeplink), CronCreate (T3 ends the process, and the job
# with it), and ListAgents (it doesn't reliably reach T3 threads).
#
# SendMessage stays allowed: its input doesn't tell a send to `main` or to a
# spawned teammate apart from a send to another session.
#
# Not caught (accepted limitation): a CLI named through a variable, `bash -c`,
# or a script file.
#
# Exit 2 + stderr is the documented PreToolUse blocking contract.

set -euo pipefail

[ -n "${T3CODE_THREAD_ID:-}" ] || exit 0

input=$(cat)
tool=$(printf '%s' "$input" | jq -r '.tool_name // empty')

block() { # <what>
  cat <<MSG >&2
BLOCKED: $1 inside a T3 Code thread.

Use T3's tools instead:
  launch a ticket     delegate_task (isolation: worktree)
  launch a discussion t3_thread_launch
  message one         t3_thread_send
  list them           t3_thread_list
  heartbeat           schedule_task
The recipes are in the agent-swarm-coordinator skill, references/t3.md. Bypass
by unregistering this hook (Claude: ~/.claude/settings.json, pi:
~/.pi/agent/extensions/pretooluse-hooks.ts).
MSG
  exit 2
}

case "$tool" in
  CronCreate|ListAgents) block "$tool" ;;
esac

command=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
[[ $command == *cmux* || $command == *supacode* ]] || exit 0

# One simple command per line. Quoted text stays inside its word (blanks become
# "_"), while comments and heredoc bodies are dropped, so only words the shell
# would run can land in command position.
simple_commands() {
  awk -v sq="'" '
    function brk() { printf "\n" }
    {
      if (doc != "") { line = $0; sub(/^\t+/, "", line); if (line == doc) doc = ""; next }
      n = length($0)
      for (i = 1; i <= n; i++) {
        c = substr($0, i, 1); two = substr($0, i, 2)
        if (quote == sq) { if (c == sq) quote = ""; else printf "%s", (c ~ /[ \t]/ ? "_" : c); continue }
        if (c == "\\") { printf "%s", substr($0, i + 1, 1); i++; continue }
        if (two == "$(") { saved[++depth] = quote; quote = ""; brk(); i++; continue }
        if (c == "`") { brk(); continue }
        if (quote == "\"") { if (c == "\"") quote = ""; else printf "%s", (c ~ /[ \t]/ ? "_" : c); continue }
        if (c == sq || c == "\"") { quote = c; continue }
        if (c == "#" && (i == 1 || substr($0, i - 1, 1) ~ /[ \t;&|(]/)) break
        if (substr($0, i, 3) == "<<<") { printf " "; i += 2; continue }
        if (two == "<<") {
          rest = substr($0, i + 2); sub(/^-?[ \t]*/, "", rest); gsub("[\"\\\\" sq "]", "", rest)
          if (match(rest, /^[A-Za-z_][A-Za-z0-9_]*/)) next_doc = substr(rest, 1, RLENGTH)
          i++; continue
        }
        if (c == ")" && depth > 0) { quote = saved[depth--]; brk(); continue }
        if (c ~ /[;&|()]/) { brk(); continue }
        printf "%s", c
      }
      if (quote == "") { brk(); doc = next_doc; next_doc = "" } else printf "_"
    }'
}

while read -ra words; do
  i=0
  while [ "$i" -lt "${#words[@]}" ]; do
    case "${words[$i]}" in
      *=*|-*|[0-9]*|then|do|else|elif|if|while|until|'!'|'{'|time|nohup|exec|sudo|env|xargs|timeout) ;;
      command) [[ ${words[$((i + 1))]:-} == -[vV] ]] && continue 2 ;;
      *) break ;;
    esac
    i=$((i + 1))
  done
  name=${words[$i]:-}
  case "${name##*/}" in
    cmux|supacode) block "the ${name##*/} CLI" ;;
    open) [[ ${words[*]} == *supacode://* ]] && block "a supacode:// deeplink" ;;
  esac
done <<< "$(printf '%s\n' "$command" | simple_commands)"

exit 0
