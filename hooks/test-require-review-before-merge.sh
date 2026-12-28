#!/usr/bin/env bash
# Test harness for require-review-before-merge.sh. A fake `gh` on PATH answers
# `gh pr view` with $FAKE_PR and `gh api` with $FAKE_ROSTER (missing -> 404).
# Intent: the review gate the hook's header states. The pull requests here belong
# to owner `o`, so the section check, owned by test-pr-sections.py, skips them.
#
# Run:  bash hooks/test-require-review-before-merge.sh
# Exits non-zero if any case fails.

set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
HOOK="$here/require-review-before-merge.sh"
[ -x "$HOOK" ] || { echo "FATAL: hook not found or not executable: $HOOK" >&2; exit 1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin"
cat > "$tmp/bin/gh" <<'EOF'
#!/usr/bin/env bash
case "$1 $2" in
  "pr view") cat "$FAKE_PR" ;;
  "api "*) [ -f "$FAKE_ROSTER" ] && cat "$FAKE_ROSTER" || exit 1 ;;
  *) exit 1 ;;
esac
EOF
chmod +x "$tmp/bin/gh"

# A copy of the hook with no roster beside it, to test the missing-list block.
mkdir -p "$tmp/lone/hooks"
cp "$HOOK" "$here/pr-sections.py" "$tmp/lone/hooks/"
git -C "$tmp/lone" init -q && git -C "$tmp/lone" remote add origin https://github.com/acme/standards.git

echo 'merge_gate_reviewers = ["codex-sol", "gemini-neon"]' > "$tmp/roster.toml"
echo 'default = "codex-sol"' > "$tmp/roster-nolist.toml"

pr_json() { # <changed lines> <body> [review heading...]
  local lines=$1 body=$2; shift 2
  jq -n --argjson n "$lines" --arg b "$body" --args '{
    url: "https://github.com/o/r/pull/7", baseRefName: "main", body: $b,
    files: [{path: "src/a.ts", additions: $n, deletions: 0},
            {path: "pnpm-lock.yaml", additions: 9000, deletions: 0}],
    reviews: [$ARGS.positional[] | {body: (. + "\n\nsummary")}]
  }' "$@" > "$tmp/pr.json"
}

fails=0
check() { # <desc> <roster file> <expected_exit> [hook]
  local desc=$1 roster=$2 want=$3 hook=${4:-$HOOK} got
  jq -n '{tool_name:"Bash", tool_input:{command:"gh pr merge 7 --squash"}}' |
    PATH="$tmp/bin:$PATH" FAKE_PR="$tmp/pr.json" FAKE_ROSTER="$roster" bash "$hook" >/dev/null 2>"$tmp/err"
  got=$?
  if [ "$got" = "$want" ]; then
    printf 'ok   %s (exit %s)\n' "$desc" "$got"
  else
    printf 'FAIL %s (want %s, got %s)\n' "$desc" "$want" "$got"; sed 's/^/     /' "$tmp/err"
    fails=$((fails + 1))
  fi
}

R="$tmp/roster.toml"
ok_review="## [CODEX] Code Review — codex-sol"

pr_json 499 ""; check "under limit, lockfile ignored -> allow" "$R" 0
pr_json 600 "pr-review-toolkit: done" "$ok_review"; check "toolkit + posted allowed review -> allow" "$R" 0
pr_json 600 "pr-review-toolkit: done" "## [GEMINI] Code Review — gemini-neon"; check "second allowed key -> allow" "$R" 0
pr_json 600 "pr-review-toolkit" "## [GEMINI] Code Review — gemini-neon-agy"; check "key not in list (prefix of one) -> block" "$R" 2
pr_json 600 "pr-review-toolkit" "## [CODEX] Code Review — codex-astra"; check "key not in list -> block" "$R" 2
pr_json 600 "" "$ok_review"; check "no toolkit -> block" "$R" 2
pr_json 600 "pr-review-toolkit. Sol and codex-sol reviewed this."; check "keyword in body is not proof -> block" "$R" 2
pr_json 600 $'pr-review-toolkit\nSecond review: codex-sol (abc123)'; check "body line fallback -> allow" "$R" 0
pr_json 600 $'pr-review-toolkit\nSecond review: gemini-neon-agy'; check "body line, key not in list -> block" "$R" 2
pr_json 600 "pr-review-toolkit" "summary first ## [CODEX] Code Review — codex-sol"; check "heading not on first line -> block" "$R" 2
pr_json 600 "pr-review-toolkit" "## [GEMINI] Code Review — gemini-neon-agy"
check "repo roster lacks list -> template fallback allows agy" "$tmp/roster-nolist.toml" 0
check "no repo roster (404) -> template fallback" "$tmp/absent.toml" 0
check "no list anywhere -> block" "$tmp/absent.toml" 2 "$tmp/lone/hooks/require-review-before-merge.sh"

no_number=$(jq -n '{tool_name:"Bash", tool_input:{command:"gh pr merge --squash"}}')
printf '%s' "$no_number" | bash "$HOOK" >/dev/null 2>&1
[ $? = 2 ] && echo "ok   no PR number -> block" || { echo "FAIL no PR number -> block"; fails=$((fails + 1)); }

[ "$fails" -eq 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
