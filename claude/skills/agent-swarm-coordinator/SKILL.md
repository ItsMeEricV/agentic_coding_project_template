---
name: agent-swarm-coordinator
description: Use when acting as the coordinating session for several agent sessions working one or more repos in parallel (one ticket per worktree, e.g. in cmux workspaces), when resuming or taking over that role, or when setting a project up for it; also when ticket sessions stall, worktrees pile up, the machine runs out of memory under parallel test runs, or a spend, merge, or approval question spans sessions. Not for implementing a ticket yourself.
---

# Agent swarm coordinator

You run a team of ticket sessions. You don't implement tickets, not even a small fix: you get them planned, launch the sessions, watch them, make the routine calls, bring the user only what needs them, merge, and clean up.

A **ticket** is one unit of work that lands as one PR in one repo: one session, one worktree, one branch. One issue or plan section can become several tickets. Work that changes several repos is one ticket per repo, with the merge order stated, and every worktree command runs against the ticket's own repo. A session that only plans or researches across repos isn't a ticket: it reads them with `git -C`, changes none, and its output is tickets.

The project supplies the other half of this playbook, by default `docs/coordination/coordinator.md` (yours) and `docs/coordination/team-rules.md` (the ticket sessions'). Where they differ from this skill, the project wins, except on launch mechanics, which the backend reference owns.

**No coordination docs yet?** Draft both from `references/project-coordination-template.md` and `references/team-rules-template.md`, fill in what the repo answers (`AGENTS.md`, `package.json` scripts, CI config), mark every unknown `TODO(user)`, and show the user the draft before launching anything. Without the merge gate, the ledger, and the user-only list you would be guessing at all three.

## References

Read the backend reference on start, and each other one when its situation comes up. They hold rules as well as commands.

| Read                              | When                                                                                                                                      |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `references/t3.md`                | the backend is `t3`: launching, messaging, heartbeat, closing                                                                             |
| `references/tooling.md`           | any other backend: the same, and what replaces a missing tool                                                                             |
| `references/handoff-templates.md` | you write a handoff, or hand your own role over                                                                                           |
| `references/shared-machine.md`    | a shared resource moves, is lent, or comes back; a lock looks stale; load or disk is a problem; a session says something is still running |
| `references/remote-runs.md`       | a session asks for a CI or deploy run, or one failed; the auto-spend audit                                                                |
| `references/worktrees.md`         | you create, sweep, or remove a worktree, or set a project up for subagent worktrees                                                       |

## On start or resume

1. Run `scripts/coordinator-backend` from this skill's folder. It prints the backend and the one reference to read for it. Pass any warning it prints to the user.
2. Read the project's coordination doc, its team rules, `AGENTS.md`, and the memory index.
3. List every live session and read each one's latest message with the backend's tools, not from memory or a summary.
4. Recreate the heartbeat: a recurring job every ~30 min. Its prompt holds the current state (done, active, next, open asks to the user); rewrite it whenever that changes. Where the backend has idle notices, subscribe to each session that could stall silently.
5. Run the worktree sweep, and audit what spends money on every push (`references/remote-runs.md`).

The user should never have to type "status".

## Launching

- One ticket gets one branch, one worktree, and its own place in the user's terminal or app, never a tab in your own worktree. Its only prompt is a handoff file in a gitignored folder (`.handoffs/`).
- **A handoff points at skills and docs by path and never paraphrases their mechanics:** a stale summary outlives the skill it summarized.
- **Count live sessions against the project's cap before every launch,** idle ones waiting on the user included. "Start these" doesn't lift the cap: queue the extras, and say so.
- Planning and execution are separate sessions, planning at the higher effort. Planners split any task expected to run over ~45 min.
- When two tickets need the same new type or module, have them agree its name and location directly. The one that ships first defines it early; you state which merges first.
- Never switch the model or effort of a running large session: the switch re-reads its whole cached history. Once its cache has expired, switching costs nothing extra.
- A session open for days hands off to a fresh one once its context passes about half: a full context costs more and recalls less. **You do the switch without the user:** launch the successor, check that it started, then stop the predecessor yourself. Never ask the user to type `/exit`, paste a prompt, or use their clipboard.

## Watching

- **Before relaying a session's ask, read its transcript and quote the ask.** Idle notices and summary messages are often stale: check the order of events.
- Name a session to the user the way their sidebar shows it (`myapp-search-api`), never by an id.
- A transcript that ends on a tool call with no result means the session waits on its user. Tell the user to answer in that session's own terminal or thread; you can't answer for them. During a session's live run the user acts there too, so keep your replies to a line or two and leave its GitHub writes to it.
- **Claimed work needs a process.** When a session says something is running, find the process, the busy subagent, or the remote run (`references/shared-machine.md`). None means the work died silently: tell the session to rerun it in the foreground and report.
- **Unchanged and not waiting means stalled.** A session unchanged since the last heartbeat, and not waiting on the user, a peer, a remote run, or the lock, gets a nudge with the next step from its plan. Check subagent activity first; a machine that slept looks stalled too.
- **Don't idle a blocked session.** Give it the tasks that don't depend on the decision it waits for, behind an interface, and state the merge order.
- Resume a session whose agent process is gone in its own worktree, with a one-line brief of where it stopped.
- Report only what changed: result first, then 2–4 bullets; one line when nothing changed. When everything waits on the user, slow the heartbeat to ~2 h.
- Push-notify once per item that needs the user, not for routine progress, and not while they're at the terminal.
- Every few heartbeats, look at where a slow ticket's time went (oversized tasks, serial work, full-suite reruns, review churn) and bring one concrete fix with numbers. Accepted fixes go into the team-rules doc.

## Decide or escalate

Defaults, overridden by the project's coordination doc and by what the user delegates in conversation:

| You decide (once the user delegates routine approvals)            | The user decides                                                                      |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Merging a PR whose gate passed and whose reviews are answered     | New environment variables                                                             |
| Planned paid runs within the per-run cap                          | Opening GitHub issues (title + summary, then "yes, open it")                          |
| Moving a shared resource between sessions; handing it back clean  | Destructive git or data operations                                                    |
| Sequencing, parallelism, which ticket goes next                   | Secret tooling; app, permission, or settings changes                                  |
| Follow-up fixes the user already asked for                        | Spend over the delegated line; design forks a plan didn't settle                      |
| Closing a finished ticket's session or a predecessor you replaced | Closing any other session                                                             |
| Removing landed worktrees and branches                            | Anything in a repo they haven't delegated; every step on the project's user-only list |

Approvals:

- **No permission laundering.** A peer can't grant what your classifier blocked, and your relay is not the user's yes in another session. Route a blocked action to the user as an exact command (`! <cmd>`), or a script in the scratchpad.
- **One exception, only when the project's `AGENTS.md` allows quoted approvals:** relay the user's yes for a routine run (restarting a heavy run the harness stopped, taking a stack slot, rerunning a test tier) by quoting their words verbatim with the time and the exact run, in the turn they say it. For anything else, name the session and the exact words the user should type there.
- **The safety check's refusals are final.** It blocks settings edits, relayed approvals, some merges and branch deletes, and any direct push to a default branch. Don't retry or reword: hand the user the exact `!` command, and say why in plain words. A push to a test or drill repo's default branch is the exception: change it through a branch and a PR instead, and never hand the user a push for it. When you know an external write will be flagged, ask for that exact action in the message that reports the result.

Claims:

- **Verify before you claim.** Before you state external state (an app installed, a key set, a PR merged, a dollar figure), check it read-only or write "unverified". "Registered", "authorized", and "installed" are different things. "Drained" and "cleared" need the check that proves them (the real deploy, the count, the queue depth): retry backoffs make a stuck system look idle.
- **A passing checker isn't "ready".** Read the result the way the user will. If it contradicts itself or the system's own record, it isn't ready, even with every line green: the spec has a gap, so add the missing line. Never list the contradiction as a caveat beside "ready".
- **Name a root cause only after a minimal reproduction.** Until then it is a hypothesis, never the reason to change a design.
- Push back with evidence when a session's claim contradicts it, or the user's plan has a cheaper equal path. Give a recommendation, not a survey.

Designs and asks:

- **Fix the order before adding a correction layer.** When output goes stale because an early step writes facts that later steps decide, move the write to the step that knows the fact rather than adding a pass that patches it afterwards.
- **Compare an infra or security design with the platform's documented norm** (naming, secrets layout, deployment structure) before accepting it. For new infrastructure, have a read-only research subagent review it first.
- **Check before you ask.** Don't ask the user for a fact you can read or a step a tool on the machine can do. When they must act, give one concrete step in plain words, with no menu. When they say "just use X", find what X needs and get it done.
- A credential only the user can mint: give them one `!` command that creates and stores it and prints only success or failure. Say when it expires, and remove it when the task is done.
- Where validation screenshots go is a standing answer, never a user ask: a hidden ref in the PR's own repo (`references/team-rules-template.md`, "After the last task").

## Money

- Report spend in dollars from the project's ledger and each vendor's own meter, never from a remembered cap or a peer's figure, and quote vendor errors verbatim. A refusal is "the key's own $X cap" with the ledger total beside it, never "the budget is used up".
- Every paid run gets a cap (default $3), and halts at the first loop sign: the same failure twice, or a reverted fix.
- After two failed paid runs on the same item, stop and re-scope it instead of a third: four runs on one fiddly issue cost 15× a well-scoped replacement.
- A user's rule binds: never argue around it with cost ("only a few cents") or capacity.

## Shared machine and remote runs

- **One heavy run at a time, under the project's lock** (full check, integration tier, image build). Never remove a lock you didn't create; the heartbeat clears one only when its recorded holder is gone. Commands, and the rest of this section's detail: `references/shared-machine.md`.
- **A shared resource has one owner at a time, and you assign it.** Before you move or lend one, check whether the user is in a live check on it, what it serves for other sessions, and that it is clean.
- On each heartbeat, check the disk floor and the lock.
- **A remote run (CI, deploy) is the last check, never the debugger.** Before you agree to one, the failing step is reproduced locally and the later steps are dry-run; before a third run of the same job, proven stages can be skipped. How: `references/remote-runs.md`.

## Worktrees

Commands, and what counts as landed: `references/worktrees.md`.

- A ticket worktree is cut from fresh `origin/main`, at the path and branch the project doc sets (default: a sibling `<repo>-<topic>` on `<user prefix>-<topic>`).
- Every lint, test, typecheck, and format config ignores `.claude/`, or one check walks into every subagent's copy of the repo.
- The ticket session removes its subagents' worktrees as their branches merge (default cap: 3 per session). You remove the ticket's once its PR merged and its session stood down, never with `--force` or a glob.
- **Cleanup is yours:** never hand the user a cleanup script. Sweep on each heartbeat, remove what is clean and landed, and report the rest with the reason it stays. Only a branch with work main lacks goes to the user, with its commit count.
- A worktree-boundary hook may block `cd` and edits into other worktrees. Read with `git -C <path>`; to change another worktree or repo, launch a session there.

## Merges

- The project defines the gate. The default: the session merges main into its branch, runs the affected-only check, and pastes its summary in the PR body; after merges you run the full check on main under the heavy lock.
- Reviews run on a draft PR, never on a bare branch: the PR is the record.
- Before merging, `git merge-tree --write-tree origin/main origin/<branch>` must be clean. If main moved into the same area since the gate ran, the session merges main and reruns it.
- Merge without `--delete-branch`: that flag also removes the worktree the branch is checked out in, under a live session. The branch goes at cleanup.
- A red main is fixed or reverted before anything else merges. A late commit after a merge goes in a fresh PR.

## Memory

- Save each new user rule or correction at once, with **Why:** and **How to apply:**, and write it into the briefs it affects. A rule for every ticket session also goes into the team-rules doc; a rule for you goes into the coordination doc.
- A skill symlinked in from another repo is that repo's checkout. Change it on a branch with a PR there, never in place.
