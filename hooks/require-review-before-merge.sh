#!/usr/bin/env bash
# PreToolUse hook, exit 2 blocks. PR sections: pr-sections.py checks them at infinitary-change-axi
# prepare, open and merge-card, and at non-bot merges (gh pr merge, GitHub and T3 tools),
# in this owner's repositories.
# Reviews: a merge of 500+ changed lines (markdown and lockfiles excluded) needs
# pr-review-toolkit named in the PR body and a second review, `## [TAG] Code Review — <key>`
# or a body line `Second review: <key>`, by a key in `merge_gate_reviewers`, read from
# the PR's base branch so a PR can't loosen its gate, else from the roster beside this.
set -uo pipefail

LIMIT=500
ROSTER=cli/agent_reviewer.toml
here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# Infinitary runs a kept copy of this file alone, so its neighbours are read
# from the installed hooks folder.
[ -f "$here/pr-sections.py" ] || here="$HOME/.claude/hooks"
fallback="$(cd -P "$here/.." 2>/dev/null && pwd)/$ROSTER"

sections() { # <call|merge|pull>, JSON on stdin
  python3 "$here/pr-sections.py" "$1" && return 0
  local code=$?
  [ "$code" = 2 ] || echo "PR sections: the check could not run (exit $code), so the call is stopped." >&2
  exit 2
}

input=$(cat)
# Only input that mentions infinitary-change-axi or merge goes further, so a
# broken tool here cannot stop other calls.
case "$input" in *infinitary-change-axi* | *merge*) ;; *) exit 0 ;; esac
tool=$(printf '%s' "$input" | jq -r '.tool_name // ""') || { echo "Blocked: jq could not read the call." >&2; exit 2; }
case "$tool:$input" in
  Bash:*infinitary-change-axi* | mcp__infinitary__app_command:*infinitary-change-axi*) sections call <<<"$input" ;;
esac
pr=""
repo=""
folder=""

case "$tool" in
  Bash)
    case "$input" in *gh*merge*) ;; *) exit 0 ;; esac
    # Parsed, so a command that only quotes `gh pr merge` is not read as a merge.
    found=$(sections merge <<<"$input") || exit 2
    [ -n "$found" ] || exit 0
    { read -r _; IFS= read -r pr; IFS= read -r repo; IFS= read -r folder; } <<<"$found"
    ;;
  mcp__github__merge_pull_request)
    pr=$(printf '%s' "$input" | jq -r '.tool_input.pullNumber // .tool_input.pull_number // ""')
    o=$(printf '%s' "$input" | jq -r '.tool_input.owner // ""')
    r=$(printf '%s' "$input" | jq -r '.tool_input.repo // ""')
    [ -n "$o" ] && [ -n "$r" ] && repo="$o/$r"
    ;;
  mcp__t3-code__pull_request_merge)
    pr=$(printf '%s' "$input" | jq -r '.tool_input.url // .tool_input.number // .tool_input.pullRequest // ""')
    ;;
  *) exit 0 ;;
esac

block() { echo "Merge blocked: $*" >&2; exit 2; }

if [ -z "$pr" ] || [[ "$pr" == -* ]]; then
  block "name the PR number explicitly so its review record can be checked."
fi

args=(pr view "$pr" --json author,body,files,reviews,url,baseRefName)
[ -n "$repo" ] && args+=(-R "$repo")
# From the folder the merge runs in, where its number means that repository's pull request.
json=$(cd "${folder:-.}" && gh "${args[@]}" 2>/dev/null) || block "could not read PR $pr to check its sections and review record."

sections pull <<<"$json"

lines=$(printf '%s' "$json" | jq '[.files[] | select(.path | test("(\\.md$|lock\\.yaml$|lock\\.json$|\\.lock$)") | not) | .additions + .deletions] | add // 0')
[ "$lines" -lt "$LIMIT" ] && exit 0

# Prints one key per line; nothing when the roster has no list. Keys are
# matched in regexes below, so only plain slugs pass.
gate_keys() {
  python3 -c 'import re, sys, tomllib
keys = tomllib.loads(sys.stdin.read()).get("merge_gate_reviewers", [])
print("\n".join(k for k in keys if isinstance(k, str) and re.fullmatch(r"[A-Za-z0-9_-]+", k)))' 2>/dev/null
}

slug=$(printf '%s' "$json" | jq -r '.url' | rg -o 'github\.com/([^/]+/[^/]+)/pull' -r '$1')
base=$(printf '%s' "$json" | jq -r '.baseRefName')
source="$ROSTER on $slug@$base"
keys=$(gh api "repos/$slug/contents/$ROSTER?ref=$base" -H 'Accept: application/vnd.github.raw' 2>/dev/null | gate_keys)
if [ -z "$keys" ]; then
  source="$fallback (fallback: $slug@$base has no merge_gate_reviewers)"
  keys=$(gate_keys < "$fallback")
fi
[ -n "$keys" ] || block "PR $pr changes $lines source lines, and no merge_gate_reviewers list was found in $ROSTER on $slug@$base or in $fallback. Add one naming the roster keys whose review counts."

body=$(printf '%s' "$json" | jq -r '.body // ""')
headings=$(printf '%s' "$json" | jq -r '.reviews[]?.body | split("\n")[0]')
missing=()
printf '%s' "$body" | rg -qi 'pr-review-toolkit' || missing+=("a pr-review-toolkit review named in the PR body")

second=""
while IFS= read -r key; do
  printf '%s\n' "$headings" | rg -qx "## \[[^]]+\] Code Review — ${key}" && { second=$key; break; }
  printf '%s\n' "$body" | rg -q "^Second review: ${key}(\s|$)" && { second=$key; break; }
done <<< "$keys"
[ -n "$second" ] || missing+=("a second review by one of: $(printf '%s' "$keys" | paste -sd, - | sed 's/,/, /g') (run \`uv run cli/agent_code_reviewer.py --pr <N> --model <key>\`, or add a PR body line \`Second review: <key>\` for one not posted to GitHub; list from $source)")

if [ ${#missing[@]} -gt 0 ]; then
  msg="PR $pr changes $lines source lines and is missing:"
  for m in "${missing[@]}"; do msg+=$'\n'"  - $m"; done
  block "$msg"$'\n'"Fix or refuse each finding with a reason, then merge."
fi
exit 0
