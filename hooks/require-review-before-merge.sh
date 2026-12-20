#!/usr/bin/env bash
# PreToolUse hook: refuses a PR merge over 500 changed lines (markdown and
# lockfiles excluded) unless it has had two reviews:
#   1. pr-review-toolkit, named in the PR body;
#   2. a second reviewer from `merge_gate_reviewers` in cli/agent_reviewer.toml,
#      proved by the review `agent_code_reviewer.py --pr` posts (heading
#      `## [TAG] Code Review — <key>`), or a PR body line `Second review: <key>`.
# The list is read from the PR's base branch, so a PR can't loosen its own gate;
# a repo without one falls back to the roster next to this hook. Covers
# `gh pr merge` in Bash and the GitHub and T3 merge tools. Exit 2 blocks.
set -uo pipefail

LIMIT=500
ROSTER=cli/agent_reviewer.toml
fallback="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)/$ROSTER"

input=$(cat)
tool=$(printf '%s' "$input" | jq -r '.tool_name // ""')
pr=""
repo=""

case "$tool" in
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // ""')
    printf '%s' "$cmd" | rg -q 'gh\s+pr\s+merge' || exit 0
    pr=$(printf '%s' "$cmd" | rg -o 'gh\s+pr\s+merge\s+(\S+)' -r '$1' | head -1)
    repo=$(printf '%s' "$cmd" | rg -o '(?:-R|--repo)[ =](\S+)' -r '$1' | head -1)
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

args=(pr view "$pr" --json body,files,reviews,url,baseRefName)
[ -n "$repo" ] && args+=(-R "$repo")
json=$(gh "${args[@]}" 2>/dev/null) || block "could not read PR $pr to check its review record."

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
