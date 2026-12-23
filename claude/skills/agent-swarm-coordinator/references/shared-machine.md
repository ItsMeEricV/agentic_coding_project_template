# Shared machine

Read this before you lend, move, or take back a shared resource, clear a lock, chase a load spike, reclaim disk, or check a session's claim that something is running. The rules hold on every backend.

## Heavy lock

A lock, not a load check: every session sees "low load" and starts at once. The lock directory holds its holder's pid and start time, so a crashed holder is detectable. The release trap is set only after `mkdir` succeeded, so a failed acquire never deletes another session's lock:

```bash
lock=/tmp/<project>-heavy.lock
until mkdir "$lock" 2>/dev/null; do sleep 15; done    # or `mkdir "$lock" || exit 0` to skip instead of wait
trap 'rm -f "$lock/holder"; rmdir "$lock"' EXIT
echo "$$ $(ps -o lstart= -p $$ | xargs)" > "$lock/holder"
# ... heavy run ...
```

Never `rm` a lock directory you didn't create. The heartbeat alone clears a dead holder's lock, with this check (the recorded pid is gone, or now belongs to another process), and tells the holder's session:

```bash
[ -s "$lock/holder" ] && read -r pid start < "$lock/holder" &&
  { [ "$(ps -o lstart= -p "$pid" 2>/dev/null | xargs)" = "$start" ] || { rm -f "$lock/holder"; rmdir "$lock"; }; }
```

Claude Code stops a background run under memory pressure, and a stopped run needs the user's go to restart. So give a long final run (a sandbox tier, an image smoke) the machine alone before it starts, rather than asking the user afterwards.

## Shared resources

A signed-in automation browser, the local app stack, a shared daemon: one owner at a time. You assign it, the holder frees it and tells you, and no move needs a manual step from the user.

Before you move or lend one:

1. Read the holder's latest messages for a check the user is doing live. Never assume the user is away: a slot lent elsewhere meets their next action with the wrong build. When they come back to a live check, move the resource back to that session first.
2. List what it serves for others: an old build's worker that pinned sessions still need, a sidecar a live session uses. A teardown by project name removes those too.
3. Check it is clean. A borrower undoes its branch's unmerged migrations, and any schema, seed, tag, or config change, before it frees the resource: left in place, they make the next build from main refuse the database. If it didn't, undo them yourself before the next holder starts, by the steps in `team-rules-template.md`, "Shared machine" (read-only check, one transaction, check again). That is a standing answer, never a user ask.

After the move, check that each thing on the list from step 2 is served again.

## Disk

Compare the container VM's free disk with the project's floor. Reclaim images no container uses and build-cache layers. Keep package-cache mounts (they keep rebuilds fast), and never prune volumes (they hold data).

## Find a session's processes

Match processes to a worktree by working directory:

```bash
wt=<worktree path>
for pid in $(pgrep -f 'vitest|jest|pytest|playwright|tsc|next build|docker build'); do
  lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | rg -q "^n$wt(/|$)" && ps -o pid=,etime=,command= -p "$pid"
done
gh run list --branch <branch> --status in_progress
```

Check for a busy subagent too (`claude agents`, or the mtimes of `<session id>/subagents/*.jsonl`). No process, no busy subagent, and no remote run means the work died.

For a load spike, go the other way, from the heaviest processes to the worktree that runs them:

```bash
ps -axo pid=,pcpu=,comm= | sort -k2 -nr | head
lsof -a -p <pid> -d cwd -Fn | rg '^n'
```
