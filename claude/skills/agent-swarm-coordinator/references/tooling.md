# Terminal backends (cmux, Supacode, herdr, tmux), and working without a tool

SKILL.md says what to do; this file says which tool does it and what replaces a missing one. Check what you have with a single `ToolSearch` (`select:SendMessage,ListAgents,CronCreate,CronList,CronDelete,PushNotification`) and `command -v cmux` before planning around any of it. `../scripts/coordinator-backend` says which backend you are on, and its mechanics beat a launch step written anywhere else, a project's coordination doc included. On the `t3` backend read `t3.md` instead of this file.

| Job                                    | Tool                                   | Without it                                                                                            |
| -------------------------------------- | -------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Open a terminal per session            | cmux, Supacode, herdr                  | `claude --bg` (background session), tmux, or the user pastes your launch command                      |
| See live sessions                      | `ListAgents`                           | a status file per ticket (below)                                                                      |
| Message a session                      | `SendMessage`                          | type into its terminal (`cmux send` / `tmux send-keys`), or a status file                             |
| Know when a session idles              | `SendMessage … notify_when_idle: true` | heartbeat only                                                                                        |
| Heartbeat                              | `CronCreate`                           | `/loop` (self-paced) or `ScheduleWakeup`; else report on each user turn and say monitoring is passive |
| Reach the user away from the terminal  | `PushNotification`                     | the project's alert route (`AGENTS.md`, What to Watch)                                                |
| Let the user follow a session remotely | Remote Control                         | skip; say so once                                                                                     |
| Keep sessions in their own worktree    | worktree-boundary hook                 | the same rule, held by discipline                                                                     |

## Launching

Every ticket session gets its own place in the user's terminal: a cmux workspace, or, in a worktree-aware terminal (Supacode, herdr), its own worktree entry with its own panes. Never open a ticket session as a new tab in the coordinator's worktree: the user can't tell sessions apart in one tab strip, and those tabs survive their worktree's removal as shells in a deleted directory.

With Supacode (prefer its CLI; `supacode://` deeplinks only where the CLI is not installed):

```bash
WT=$(supacode repo worktree-new -r <repo id> --branch <branch> --base origin/main --fetch \
  --name <workspace name> --background)
TAB=$(supacode tab new -w "$WT" --background --title "<workspace name>" \
  -i "claude --model <model> --effort <effort> --remote-control")
```

- Capture every id that `worktree-new`, `tab new`, and `pane split` print: an omitted `-w`/`-t` means whatever the user has focused.
- The worktree shows in Supacode's sidebar under its own name, with its own pane; the session runs there, not in the coordinator's tab strip.
- Send the brief with `SendMessage` once the session's `ListAgents` row appears: Supacode has no send-text.
- Close a finished one: close its tabs (`supacode tab list -w "$WT"`, then `tab close`), then `supacode worktree archive -w "$WT" --background`. The worktree goes in the sweep, once it has landed (`worktrees.md`).

With herdr, or another worktree-aware terminal: the same shape through its own CLI (check `--help` first): create the worktree through it, then start the session in that worktree's pane.

With cmux:

```bash
CMUX_QUIET=1 cmux new-workspace --name "<workspace name>" --cwd <worktree> --focus false \
  --command "claude --model <model> --effort <effort> --remote-control '<title>' 'Read <handoff path> and follow it.'"
```

- `--focus false` keeps the user's current pane.
- Name workspaces and Remote Control titles the same way, with the project and ticket (`<Project> T<n> <topic>`), so the user finds them on a phone.
- A running session without Remote Control: `cmux send --workspace <ref> "/remote-control"`, then `cmux send-key --workspace <ref> Enter`.
- Read its screen: `cmux read-screen --workspace <ref> --lines 40`.
- Close a finished one: `cmux workspace close workspace:<n>`. Close only a finished ticket's session or a predecessor you replaced; any other is the user's call.

Run `cmux --help` for the current subcommands before scripting against them; the CLI moves faster than this file.

Without cmux, Claude Code's own background sessions: `cd <worktree> && claude --bg --model <model> --effort <effort> --remote-control '<title>' 'Read <handoff path> and follow it.'` prints an id; `claude agents` lists them, `claude logs <id>` shows recent output, `claude attach <id>` opens one for the user, `claude stop <id>` stops it (the conversation is kept). Check `claude --help` first: these are recent.

With tmux: `tmux new-window -d -n "<name>" -c <worktree> "claude … 'Read <handoff path> and follow it.'"`.

Without any of these: give the user the `cd <worktree> && claude …` line to paste into a new terminal, one per session, and wait for them to confirm it started.

## Reading a session's transcript

Claude Code writes each session to `~/.claude/projects/<cwd with every non-alphanumeric character replaced by ->/<session id>.jsonl`. The latest assistant text:

```bash
dir=~/.claude/projects/$(echo "<worktree>" | sed 's|[^A-Za-z0-9]|-|g')
f=$(ls -t "$dir"/*.jsonl | head -1)
tail -n 60 "$f" | jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="text") | .text'
```

Subagent transcripts sit beside it (`<session id>/subagents/`); their mtimes show whether a stalled session's subagent is still working. For a non-Claude harness, read its own session log, or its terminal (`cmux read-screen`, `tmux capture-pane -p`).

### Blocked on a prompt

A transcript whose last message is a tool call with no result means the session waits on its user (a permission prompt, a question). A tool that is still running looks the same, so confirm with the file's mtime and the screen:

```bash
tail -n 5 "$f" | jq -rs 'map(select(.type=="assistant" or .type=="user")) | last
  | if .type=="assistant" and ([.message.content[]? | select(.type=="tool_use")] | length) > 0
    then "WAITING: " + ([.message.content[] | select(.type=="tool_use") | .name] | join(",")) else "ok" end'
cmux read-screen --workspace <ref> --lines 40
```

Quote the prompt to the user and point them at that session's terminal (or Remote Control). You can't answer for them.

## Stalled and exited sessions

Is the work it claims still running? `shared-machine.md`, "Find a session's processes".

A screen is stalled when it is byte-identical to the last heartbeat's and the transcript shows no wait on the user, a peer, a run, or the lock. Hash it each heartbeat and compare:

```bash
cmux read-screen --workspace <ref> --lines 40 | shasum | cut -d' ' -f1
```

An exited session: `cmux list-workspaces` shows the workspace but `ps -axo command= | rg 'claude.*<title>'` finds no agent process. Resume it in place, then send the brief:

```bash
cmux send --workspace <ref> "cd <worktree> && claude --resume"
cmux send-key --workspace <ref> Enter
```

## Messaging

- `ListAgents` rows carry each session's name and cwd. Address sessions by the name in their handoff; check with `ListAgents` when a send fails.
- `notify_when_idle` fires once. Subscribe only while a session is mid-work and could stall silently; not on a stand-down message, and not when its next step is to message you ("PR #N open", "done"), because that message arrives first and the notice lands later, stale (answer a stale one in a few words). Re-subscribe after each notice while that holds, unless the session is waiting on its own background run: it counts as idle, so the new subscription fires at once. Watch the run's process instead.

**Status files (no messaging).** Each handoff tells its session to keep `.handoffs/status/<ticket>.md` current: state, the last thing done, and any open ask quoted in full. The heartbeat reads them all. Slower and coarser than messages; say so to the user.

## Heartbeat

`CronCreate` with a ~30 min recurring schedule off the :00/:30 marks (e.g. `7,37 * * * *`). The prompt is self-contained: the current state, then "check each session, sweep worktrees, report only what changed". Rewrite it (delete and recreate) when the state changes. `CronList` on resume: a job from a dead session is gone, so recreate it.
