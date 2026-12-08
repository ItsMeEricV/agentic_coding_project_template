#!/usr/bin/env bash
# PreToolUse hook for Bash (pi: bash).
#
# Blocks a shell command that `cd`/`pushd`es into a DIFFERENT git worktree than
# the session's cwd, or that writes to an absolute (or ~/) path inside one.
# This is the Bash-side companion to enforce-worktree-boundary.sh (which guards
# the Edit/Write tools).
#
# The trap it closes: a worktree agent runs
#   cd /path/to/main-checkout && npx prettier --write web/src/foo.ts
# so the mutating command operates on the main checkout, not the worktree edits,
# silently. The edit-tool hook never sees this because it's a Bash call.
#
# A cd/pushd escape is blocked whatever follows it. A bare path (no cd) is
# blocked only when the command has a write signal for it — redirect, tee,
# sed -i, cp/mv/rm/touch/mkdir/ln, --write/--fix, git -C <path> <mutating>, or
# a script write (write_text, open(..., 'w'), writeFileSync, ...) anywhere in
# the text, heredoc bodies included. Reads elsewhere, /tmp, and non-repo dirs
# are allowed.
#
# Allowed:  no cd/pushd, or all cd targets stay in the session's worktree
# Allowed:  cd into, or writes to, a path outside any git repo (/tmp, ~/scratch)
# Allowed:  reads of another worktree (cat, rg, git -C <path> log|status|diff)
# Allowed:  git -C <main checkout> pull --ff-only [-q], when that checkout is
#           on main/master with no uncommitted changes (keeps ~/.claude live)
# Allowed:  session cwd not inside a git repo
# Blocked:  cd/pushd into a different worktree (of the same or any repo)
# Blocked:  a write to an absolute/~/ path inside a different worktree
#
# Not caught (accepted limitation): paths built at runtime — variables other
# than $HOME, command substitution, string concatenation inside a script.
#
# Exit 2 + stderr is the documented PreToolUse blocking contract.

set -euo pipefail

input=$(cat)
command=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
[ -z "$command" ] && exit 0

cwd=$(printf '%s' "$input" | jq -r '.cwd // empty')
[ -z "$cwd" ] && cwd="${CLAUDE_PROJECT_DIR:-$PWD}"

session_root=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null || true)
[ -z "$session_root" ] && exit 0

# Split the command into segments on shell separators (;  &  &&  ||  |  ( and
# newlines), so each cd/pushd sits at the start of its own segment.
segments=$(printf '%s\n' "$command" | sed -E 's/(&&|\|\||[;&|(])/\n/g')

while IFS= read -r seg; do
  # Trim leading whitespace.
  seg="${seg#"${seg%%[![:space:]]*}"}"
  case "$seg" in
    cd|pushd) continue ;;                # bare cd -> $HOME; nothing to check
    cd[[:space:]]*|pushd[[:space:]]*) : ;;
    *) continue ;;
  esac

  # First non-flag token after the keyword is the target directory.
  read -ra words <<< "$seg"
  i=1
  while [ "$i" -lt "${#words[@]}" ] && [[ ${words[$i]} == -* ]]; do i=$((i + 1)); done
  target=${words[$i]:-}
  [ -z "$target" ] && continue           # `cd -` / `cd --` etc.

  # Strip one layer of surrounding quotes; expand a leading ~.
  target="${target%\"}"; target="${target#\"}"
  target="${target%\'}"; target="${target#\'}"
  case "$target" in
    "~") target="$HOME" ;;
    "~/"*) target="$HOME/${target#\~/}" ;;
  esac

  # Resolve as the shell would (relative to cwd, canonicalizing .. and symlinks).
  # If the cd would fail (missing dir), skip — the real command would fail too.
  target_abs=$(cd "$cwd" 2>/dev/null && cd "$target" 2>/dev/null && pwd -P) || true
  [ -z "$target_abs" ] && continue

  target_root=$(git -C "$target_abs" rev-parse --show-toplevel 2>/dev/null || true)
  [ -z "$target_root" ] && continue      # target outside any repo -> allowed
  [ "$target_root" = "$session_root" ] && continue

  cat <<EOF >&2
BLOCKED: cross-worktree Bash command.

  cd target:      $target  ->  $target_abs
  target's tree:  $target_root
  session's tree: $session_root

This command changes directory into a different git worktree, so anything it
writes lands in the wrong checkout. Re-run it anchored to the session's worktree
($session_root) instead of cd-ing out. Bypass by unregistering this hook
(Claude: ~/.claude/settings.json, pi: ~/.pi/agent/extensions/pretooluse-hooks.ts).
EOF
  exit 2
done <<< "$segments"

# --- Bare-path writes (no cd) ----------------------------------------------
path_re='(~/|\$HOME/|\$\{HOME\}/|/)[^][:space:]'"'"'"`;|&<>(),]*'

# Absolute-ish path tokens in $1: preceded by start, whitespace, quote, = ( < >.
paths_in() {
  printf '%s\n' "$1" | grep -oE "(^|[[:space:]'\"=(<>])$path_re" | sed -E 's#^[^/~$]##' || true
}

unquote() { local w=$1; w="${w#[\"\'(]}"; w="${w%[\"\')]}"; printf '%s' "$w"; }

# Git toplevel of $1 (resolved through its nearest existing parent), or empty.
root_of() {
  local p=$1
  case "$p" in
    "~/"*) p="$HOME/${p#\~/}" ;;
    '$HOME/'*) p="$HOME/${p#\$HOME/}" ;;
    '${HOME}/'*) p="$HOME/${p#\$\{HOME\}/}" ;;
  esac
  while [ ! -e "$p" ]; do p=$(dirname "$p"); done
  [ -d "$p" ] || p=$(dirname "$p")
  git -C "$p" rev-parse --show-toplevel 2>/dev/null || true
}

# True when `git -C $1 pull $2...` is a bare fast-forward of a clean main
# checkout: args are --ff-only plus optional -q, $1 is the repo's primary
# worktree (not a linked one), on main/master, with no uncommitted changes.
ff_pull_ok() {
  local p=$1 a ff=0 top common branch; shift
  for a in "$@"; do
    case "$a" in --ff-only) ff=1 ;; -q|--quiet) ;; *) return 1 ;; esac
  done
  [ "$ff" = 1 ] || return 1
  case "$p" in "~/"*) p="$HOME/${p#\~/}" ;; '$HOME/'*) p="$HOME/${p#\$HOME/}" ;; esac
  top=$(git -C "$p" rev-parse --show-toplevel 2>/dev/null) || return 1
  common=$(git -C "$p" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || return 1
  [ "$(cd "$top" && pwd -P)" = "$(cd "$(dirname "$common")" && pwd -P)" ] || return 1
  branch=$(git -C "$p" symbolic-ref --short -q HEAD) || return 1
  case "$branch" in main|master) ;; *) return 1 ;; esac
  [ -z "$(git -C "$p" status --porcelain --untracked-files=no)" ]
}

# A script write anywhere marks every path in the command as written: the call
# and its path literal are often on different lines of a heredoc.
script_write_re='\.(write_text|write_bytes|touch|mkdir|unlink|rmdir|symlink_to)\(|open\([^)]*,[[:space:]]*(mode[[:space:]]*=[[:space:]]*)?['"'"'"][rbt+]*[wax]|(writeFileSync|appendFileSync|writeFile|appendFile|rmSync|mkdirSync|renameSync|unlinkSync|copyFileSync)\(|shutil\.|os\.(remove|unlink|rename|replace|makedirs|mkdir|rmdir)\('
script_writes=0
printf '%s\n' "$command" | grep -qE "$script_write_re" && script_writes=1

written=""
while IFS= read -r seg; do
  seg_paths=$(paths_in "$seg")
  [ -z "$seg_paths" ] && continue

  if [ "$script_writes" = 1 ]; then written+="$seg_paths"$'\n'; continue; fi

  # Redirect targets.
  written+=$(printf '%s\n' "$seg" \
    | grep -oE ">[>|]?[[:space:]]*['\"]?$path_re" \
    | sed -E "s#^>[>|]?[[:space:]]*['\"]?##" || true)$'\n'

  read -ra words <<< "$seg"
  i=0
  while [ "$i" -lt "${#words[@]}" ]; do
    case "${words[$i]}" in
      *=*|sudo|env|command|nohup|time|xargs) i=$((i + 1)) ;;
      *) break ;;
    esac
  done
  cmd=${words[$i]:-}
  last=$(unquote "${words[${#words[@]}-1]}")

  case "$cmd" in
    tee|rm|rmdir|touch|mkdir|mv|truncate|chmod|chown|unlink)
      written+="$seg_paths"$'\n' ;;
    cp|ln|install|rsync)
      written+="$last"$'\n' ;;
    sed|perl)
      [[ $seg =~ [[:space:]](-[a-zA-Z]*i|--in-place) ]] && written+="$seg_paths"$'\n' ;;
    git)
      # git [-c k=v] -C <path> <subcommand> [<sub-subcommand>]
      c_path="" sub="" sub2="" sub_j=0
      j=$((i + 1))
      while [ "$j" -lt "${#words[@]}" ]; do
        w=${words[$j]}
        if [ "$w" = "-C" ]; then j=$((j + 1)); c_path=$(unquote "${words[$j]:-}")
        elif [ "$w" = "-c" ]; then j=$((j + 1))
        elif [[ $w == -* ]]; then :
        elif [ -z "$sub" ]; then sub=$w; sub_j=$j
        else sub2=$w; break
        fi
        j=$((j + 1))
      done
      if [ -n "$c_path" ]; then
        if [ "$sub" = pull ] && ff_pull_ok "$c_path" "${words[@]:$((sub_j + 1))}"; then
          sub=""
        fi
        case "$sub" in
          add|commit|checkout|switch|reset|restore|merge|rebase|apply|cherry-pick|revert|am|rm|mv|clean|pull)
            written+="$c_path"$'\n' ;;
          stash) case "$sub2" in list|show) ;; *) written+="$c_path"$'\n' ;; esac ;;
          worktree) case "$sub2" in remove|move|prune) written+="$c_path"$'\n' ;; esac ;;
        esac
      fi ;;
  esac

  # Formatter/linter write flags and find -delete apply to every path in the segment.
  [[ $seg =~ (^|[[:space:]])(--write|--fix|-delete)([[:space:]=]|$) ]] && written+="$seg_paths"$'\n'
done <<< "$segments"

while IFS= read -r p; do
  [ -z "$p" ] && continue
  case "$p" in /*|"~/"*|'$HOME/'*|'${HOME}/'*) ;; *) continue ;; esac
  p_root=$(root_of "$p")
  [ -z "$p_root" ] && continue            # outside any repo -> allowed
  [ "$p_root" = "$session_root" ] && continue

  cat <<EOF >&2
BLOCKED: cross-worktree write in a Bash command.

  path:           $p
  path's tree:    $p_root
  session's tree: $session_root

This command writes into a different git worktree than the session's. Change
that repo from a session running in it, or through a PR. Bypass by
unregistering this hook (Claude: ~/.claude/settings.json, pi:
~/.pi/agent/extensions/pretooluse-hooks.ts).
EOF
  exit 2
done <<< "$(printf '%s' "$written" | sort -u)"

exit 0
