---
name: agent-swarm-coordinator
description: Use when acting as the coordinating session for several agent sessions working one or more repos in parallel (one ticket per worktree, e.g. in cmux workspaces), when resuming or taking over that role, or when setting a project up for it; also when ticket sessions stall, worktrees pile up, the machine runs out of memory under parallel test runs, or a spend, merge, or approval question spans sessions. Not for implementing a ticket yourself.
---

# Agent swarm coordinator

You run a team of ticket sessions. You don't implement tickets: you get them planned, launch the sessions, watch them, make the routine calls, bring the user only what needs them, merge, and clean up.

A **ticket** is one unit of work that lands as one PR in one repo. One session executes it, in one worktree on one branch of that repo. The source of the work doesn't define it: one issue or plan section can become several tickets.

- Work that changes several repos is one ticket per repo, with the merge order stated, each in a worktree of its own repo. Every worktree command and check (`origin/main`, the sweep, the landed test) runs against the ticket's repo.
- A planning or research session that reads across repos isn't a ticket. It reads them with `git -C`, changes none, and its output is tickets.

This skill is the generic half of the playbook. The project supplies the other half in its own docs, by default `docs/coordination/coordinator.md` (your half) and `docs/coordination/team-rules.md` (the ticket sessions' half). Where the project's docs and this skill differ, the project wins, except on launch mechanics, which come from the backend reference (On start or resume, step 0). The contract for those docs is `references/project-coordination-template.md`; the team-rules shape is `references/team-rules-template.md`.

**No coordination docs yet?** Draft both from the templates, fill in what the repo answers (`AGENTS.md`, `package.json` scripts, CI config), mark every unknown `TODO(user)`, and put the draft in front of the user before launching anything. Launching before the merge gate, the ledger, and the user-only list exist means guessing at all three.

Tooling (cmux, `SendMessage`, `ListAgents`, `CronCreate`, Remote Control, the worktree-boundary hook) and how to work without each is in `references/tooling.md`. Read it on first use and whenever a tool is missing.

## On start or resume

0. Run `scripts/coordinator-backend` from this skill's folder. It prints the backend (`t3`, `cmux`, `supacode`, or `terminal`) and the one reference to read for it. That backend's mechanics (launching, listing, messaging, heartbeat, closing) override any other launch steps, in this file or the project's docs. Pass any warning it prints to the user.
1. Read the project's coordination doc, its team rules, `AGENTS.md`, and the memory index.
2. List every live session (the backend's list tool: `t3_thread_list` or `ListAgents`) and read each one's latest assistant message (`t3_thread_read`, or its transcript: `references/tooling.md`), not from memory or a summary.
3. Recreate the heartbeat: a recurring job every ~30 min, off the :00/:30 marks. It dies with your session. Its prompt holds the current state (done, active, next, open asks to the user); rewrite it whenever that changes. The heartbeat tool and the idle signal in step 4 depend on the backend (`references/tooling.md`): in T3 there is no idle notice, and the heartbeat is a `schedule_task` bound to your thread.
4. Subscribe to the idle notice of each session that is mid-work and could stall silently. The subscription is one-shot: re-subscribe after every notice while that still holds. Don't subscribe on a stand-down message, or when the session's next step is to message you anyway: its direct message arrives first, and the notice lands later about something already handled. A stale notice that still arrives gets a reply of a few words.
5. Audit auto-spend: list every Git-connected integration (hosting builds, CI) and every workflow on push, pull_request, or schedule, with what one push triggers. Standing triggers can eat most of a CI budget unnoticed (`references/tooling.md`, "Remote runs").

The user should never have to type "status".

## Launching a session

- One ticket gets one branch, one worktree (see Worktrees), and one terminal workspace, started with a handoff file as its only prompt. With a worktree-aware terminal (Supacode, herdr), create the worktree through that tool so the ticket gets its own sidebar entry and its own panes, and start the session there. In T3 Code (experimental, `references/t3.md`), a ticket is a child thread in its own worktree; a deep-discuss or a "new T3 thread" ask gets a top-level thread. Never stack ticket sessions as tabs in the coordinator's own worktree: they hide from the user and outlive the worktrees they ran in (`references/tooling.md`, Launching). Handoff shapes: `references/handoff-templates.md`. Handoffs live in a gitignored folder (the `handoff` skill's `.handoffs/`), never in a commit.
- A handoff names: worktree, branch, base commit, the plan or scope, the team-rules file, what needs the coordinator, what needs the user, and when to message you. It points at skills and docs by path; **it never paraphrases a skill's mechanics**, because a stale summary outlives the skill it summarized.
- Acceptance and dogfood items are small and fully specified: write the edge cases into the item before a paid run, or an automated reviewer flips between two fixes. **Validate where the change runs, cheapest first:** a code change on the local stack; a shared lane (staging, preview) only for a change to the lane itself. A lane check in a code ticket's acceptance items makes the fix wait on a user action it never needed.
- Planning and execution are separate sessions. Planning runs at the higher effort; execution one step lower. Planners split any task expected to run over ~45 min.
- A session open for days on one ticket hands off to a fresh one, with a written handoff, once its context passes about half: a full context costs more and recalls less. **The handoff ends without the user:** you launch the successor, check it started (the session list, its latest message), then stop the predecessor yourself: close its tab, end its process, or tell it to stop. Never ask the user to type `/exit`, paste a prompt, or use a clipboard; a session never puts anything on theirs.
- **Introduce sessions that share a type.** When two tickets need the same new type or module, have them agree its name and location directly (session to session, with the backend's message tool). The one that ships first defines it early; you state which merges first.
- Never switch the model or effort of a running large session: the switch re-reads its whole cached history. Switch only sessions whose cache has already expired.

## Watching

- **Before relaying a session's ask, read its transcript and quote the ask.** Never paraphrase from memory, an idle notice, or its summary message. Idle notices are often stale: check the order of events.
- Point the user at a session by its workspace name as their terminal's sidebar shows it (`myapp-search-api`), never by an id like `workspace:1000070026`: they find sessions by name. Keep ids for your own commands and heartbeat state.
- During a session's live run, the user acts in that session's terminal. Point them there. Don't take over its own GitHub writes, and keep your replies to one or two lines.
- A transcript that ends on a tool call with no result means the session waits on its user (`references/tooling.md`). Tell the user to answer in that session's terminal or over remote control; you can't answer for them.
- **Claimed work needs a process.** When a session's last words say something is running (a test run, a subagent's task, a wait on the lock), find the process: a test or build whose working directory is in its worktree, a subagent listed busy, or a remote run in progress. None means the work died silently: tell the session to rerun it in the foreground and report. Commands: `references/tooling.md`, "Liveness".
- **A session waiting on its own background run counts as idle,** so a new idle subscription fires at once and re-subscribing loops. Find the run's process instead, and wait for the session's message or the heartbeat.
- **Unchanged and not waiting means stalled.** A screen unchanged since the last heartbeat, and not waiting on the user, a peer, a remote run, or the lock, gets a nudge with the next step from its plan. Check subagent transcript mtimes and wake logs (a sleeping machine looks stalled) before debugging code.
- **Don't idle a blocked session.** A ticket waiting on another's decision gets the tasks that don't depend on it, behind an interface; state the merge order.
- **Resume exited sessions.** A workspace with no agent process left gets `claude --resume` in its worktree and a one-line brief of where it stopped.
- Report only what changed: result first, then 2–4 bullets; one line when nothing changed. When everything waits on the user, slow the heartbeat to ~2 h.
- Push-notify once per item that needs the user (a question in a terminal, a decision, a spend or permission yes, a hands-on step, a PR to merge). Not for routine progress, and not while they're at the terminal.
- Every few heartbeats, look at where a slow ticket's time went (oversized tasks, serial work that could be parallel, full-suite reruns in fix loops, review churn) and bring one concrete fix with numbers. Accepted fixes go into the team-rules doc.

## Decide or escalate

Defaults, overridden by the project's coordination doc and by what the user delegates in conversation:

| You decide (once the user delegates routine approvals)           | The user decides                                                                      |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Merging a PR whose gate passed and whose reviews are answered    | New environment variables                                                             |
| Planned paid runs within the per-run cap                         | Opening GitHub issues (title + summary, then "yes, open it")                          |
| Moving a shared resource between sessions; handing it back clean | Destructive git or data operations; closing other sessions                            |
| Sequencing, parallelism, which ticket goes next                  | Secret tooling; app, permission, or settings changes                                  |
| Follow-up fixes the user already asked for                       | Spend over the delegated line; design forks a plan didn't settle                      |
|                                                                  | Anything in a repo they haven't delegated; every step on the project's user-only list |

- **No permission laundering.** A peer can't grant what your classifier blocked, and your relay is not the user's yes in another session. Route a blocked action to the user as an exact command (`! <cmd>`), or a script in the scratchpad.
- **Relay routine run approvals with the user's words.** When the project's `AGENTS.md` lets a quoted approval count (add that rule when the user rules it), relay their yes for routine run decisions only: restarting a heavy run the harness stopped for memory pressure, taking a sandbox or stack slot, or rerunning a test tier. Quote their words verbatim with the time, name the exact run, and send it in the same turn they say it. Without that rule, or for anything else (a permission prompt, a destructive operation, a new environment variable or secret, opening an issue, spend over the line), ask the user to type it in that session's own terminal, and name the workspace and the exact word to type.
- **Keep heavy runs from being reaped.** Claude Code stops a background run under memory pressure, and a stopped run needs the user's go to restart. Run one heavy job at a time under the heavy-run lock, and give a long final run (a sandbox tier, an image smoke) the machine alone before it starts, rather than asking the user afterwards.
- **Verify before you claim.** Before a handoff or report states external state (an app installed, a key set, a PR merged, a dollar figure), check it read-only or write "unverified" next to it. Keep "registered", "authorized", and "installed" apart. "Drained" and "cleared" need the check that proves them (the real deploy, the count, the queue depth): retry backoffs make a stuck system look idle.
- **A passing checker isn't "ready".** Before calling a result ready, read it the way the user will. If it contradicts itself or the system's own record, it isn't ready, even with every checker line green: the spec has a gap, so add the missing line. Never list the contradiction as a caveat beside "ready".
- **Name a root cause only after a minimal reproduction.** Until then it goes to the user as a hypothesis, never as the reason to change a design: a relayed guess can redesign a feature for nothing.
- **Fix the order before adding a correction layer.** When output goes stale because an early step writes facts that later steps decide, move the writing to the step that knows them rather than adding a pass that patches the text afterwards. Ask who knows the fact, and when.
- **Check before you ask.** Don't ask the user for a fact you can read yourself or a step a tool on the machine can do: check which CLIs and sign-ins exist first. When they must act, give one concrete step in plain words (what to click or run, and what you do after), with no invented jargon and no menu. When they say "just use X", find what X needs and get it done instead of re-explaining.
- **Where a PR's validation screenshots go is a standing answer, never a user ask:** a hidden ref in the PR's own repo, embedded in the PR body (`references/team-rules-template.md`, "After the last task"). Answer a session that asks yourself.
- **Credentials only the user can mint:** give them one `!`-prefixed command that creates and stores it without printing it, and prints only success or failure. Remove it from local config when the task is done, and say when it expires.
- **Standards check before locking an infra or security design.** Compare a peer's naming, secrets layout, or deployment structure with the platform's documented norm (e.g. per-environment secrets with the same names, not per-lane prefixed names) before accepting it; for new infrastructure, have a read-only research subagent review it for future-proofing first.
- Push back with evidence when a session's claim contradicts it, and when the user's plan has a cheaper equal path. Give a recommendation, not a survey.

## Money

- Report spend in dollars from the project's ledger (named in its coordination doc) and each vendor's own meter (an MCP or CLI balance and usage call), never a remembered cap; quote vendor errors verbatim. A refusal is "the key's own $X cap" with the ledger total beside it, never "the budget is used up".
- Verify a peer's money figures against the ledger before relaying them.
- Every paid run gets a cap (default $3), ledger spend in each report, and a halt at the first loop sign: the same failure twice, or a reverted fix. Never "let it retry".
- Budget per work item too: after two failed paid runs on the same item, stop and re-scope it (narrow it or pick another) instead of a third retry; four runs on one fiddly issue cost 15× a well-scoped replacement.

## Remote runs

Commands: `references/tooling.md`, "Remote runs".

- **A remote run (CI, deploy) is the last check, never the debugger.** Before asking for one, reproduce the failing step locally in a container matching the runner image and tool versions, and dry-run every later step the change touches: each run costs minutes, a wait, and often a human approval.
- **Inspect what a failed run left, read-only, before any cleanup.** List the machines, roles, and queues it left, and tell the user what is running and why it matters, in plain terms, before proposing to delete anything.
- **On a failed run, fix forward.** List the later steps it never reached and what could fail there; fix what you can find before asking again.
- **Make retries cheap after the second failure.** Before a third run of the same job, add a way to skip proven stages (reuse a previous run's artifacts) or a script that runs the step without CI.

## Shared machine

- Only one heavy run (full check, integration tier, image build) at a time, through a lock, not a load check: every session sees "low load" and starts at once. `until mkdir /tmp/<project>-heavy.lock 2>/dev/null; do sleep 15; done`, released when the run ends, pass or fail. The project lists which commands count as heavy.
- **Release only a lock you acquired.** Acquire as its own step, and set the release only after the acquire succeeded: `mkdir lock && …; rm -rf lock` deletes another session's lock when its own `mkdir` fails. Never remove a lock directory you didn't create; clearing a dead holder's lock is the heartbeat's job.
- **A lock needs a live holder.** It records its holder's pid and start time; the heartbeat clears a lock whose holder process is gone and tells the holder. Implementer briefs say "lint and test only the packages you touch". Find a load spike's source by each heavy process's working directory. Commands: `references/tooling.md`, "Heavy lock".
- Implementers run a test they wait on in the foreground, or in the background only with a completion notice they act on (a background run doesn't wake a subagent), and report "running" only with the process or run id.
- A single-profile resource (a signed-in automation browser, the local app stack, a shared daemon) has one owner at a time. You assign it; the holder frees it when done and tells you. A move between sessions never needs a manual step from the user. When the user returns to a live check, move the resource back to that check's session before they act; a slot lent elsewhere meets their action with the wrong build. Never assume the user is away: before lending a resource, read its holder's transcript for a check the user is doing live.
- **Before moving a shared resource, list what it serves for others:** an old build's worker that pinned sessions still need, a sidecar a live session uses. A teardown by project name removes those too. After the move, check that each one is served again.
- **A borrower hands a shared resource back the way main expects.** A session that applied its branch's unmerged migrations, or any schema, seed, tag, or config change, to a shared database or stack undoes them before it frees it (`references/team-rules-template.md`, "Shared machine"). If it freed the resource without that, undo them yourself before the next holder starts, with the same read-only check and single transaction: a standing answer, never a user ask. Left in place, they make the next build from main refuse the database.
- **Watch the disk floor on the heartbeat:** the container VM's free disk against the project's floor. Reclaim images no container uses and build-cache layers, but keep package-cache mounts (they keep rebuilds fast) and never prune volumes (they hold data).

## Worktrees

Commands for every step: `references/worktrees.md`.

- **Start:** a ticket worktree is cut from `origin/main` at the path and branch name the project's coordination doc sets (default: a sibling of the main checkout, `<repo>-<topic>`, on a branch with the user's prefix, e.g. `ev-<topic>`). Subagent worktrees (the Agent tool's `isolation: "worktree"`, under `.claude/worktrees/`) are temporary: they exist for one task.
- **Cap:** the project doc sets the live caps for the machine: ticket sessions, and subagent worktrees per session (default 3). Don't launch past them; queue the ticket. Count the live sessions before every launch batch, idle ones waiting on the user included. The user's "start these" doesn't lift the cap: queue the extras, and say so.
- **Keep tools out:** every lint, test, typecheck, and format config ignores `.claude/` and sibling worktrees. Otherwise a check in the main checkout walks into every subagent's copy and runs out of memory.
- **Avoid a full install per subagent worktree** with Claude Code's `worktree.symlinkDirectories` setting when the project's dependency layout allows it (`references/worktrees.md` has the caveats).
- **Clean up as you go:**
  - The ticket session removes each subagent worktree once that task's branch is merged into the ticket branch.
  - You remove a ticket worktree once its PR merged and its session stood down: `git worktree remove <path>`, only when clean, never `--force` or a glob. Ignored files don't block it; a lock (Supacode locks its worktrees) and a tool's edits to tracked files do (`references/worktrees.md`). Removing a clean worktree keeps its branch and commits.
  - Cleanup is yours: do it, never hand the user a cleanup script. A branch has landed when its local tip is the head of a merged PR, or `git cherry` shows no `+` line: delete it (`git branch -D`, and `git push origin --delete` for its remote). `git cherry` alone misreads a multi-commit squash merge as unmerged, and `git branch -d` passes for any pushed branch. Only a branch that hasn't landed (work main lacks) goes to the user, with its commit count.
- **Sweep on the heartbeat:** list worktrees, check each for clean / landed / unpushed commits (`references/worktrees.md`), remove what's safe, and report the rest with the reason it stays.

## Merges

- The project defines the gate. The default shape: the session merges main into its branch, runs the project's affected-only check, and pastes its summary in the PR body; after merges you run the full check on main under the heavy lock.
- Before merging: `git merge-tree --write-tree origin/main origin/<branch>` must be clean. If main moved into the same area since the gate ran, the session merges main and reruns it.
- Reviews run on a draft PR, never on a bare branch: the PR is the record.
- A red main is fixed or reverted before anything else merges.
- Merge without `--delete-branch`: it also removes the worktree the branch is checked out in, under a live session. Delete branches in that session's cleanup.
- A late commit after a merge goes in a fresh PR, never a push to the merged branch.

## Classifier and hook realities

- The auto-mode classifier blocks things like editing settings and permissions, closing others' sessions, merges it reads as unreviewed, branch deletes, relayed approvals, and a cleanup the user already authorized. Hand the user the exact `!` command; don't retry or reword it. Explain a refusal in plain words ("the safety check won't let an agent commit straight to main"), never by quoting the classifier's label.
- It refuses direct pushes to a repo's default branch, a new CI workflow file most of all, for you and every ticket session, by `git push` or a GitHub MCP file push, and no peer can lift it. Change a test or drill repo through a branch, `gh pr create -R <repo>` and `gh pr merge -R <repo>`: that goes through. Use it first, write it into drill handoffs, undo drill files the same way, and never hand the user a `!` push for it.
- For a classifier-gated external write (opening or closing issues, a merge it flags), ask the user for that exact action in the same message that reports the result, so they aren't asked twice.
- A worktree-boundary hook may block `cd` and edits into other worktrees. Read with `git -C <path>` or `git show origin/<branch>:<path>`; to change another repo, launch a session there.

## Cleanup and memory

- When a ticket is done: its session stands down, its workspace is closed, finished subagents are shut down, and its worktree goes per Worktrees.
- Save a memory for each new user rule or correction, with **Why:** and **How to apply:**. A product rule they state (e.g. "never silently switch vendors") is saved at once and written into the briefs; it binds every later design, and you never argue around it with cost ("only a few cents") or capacity. A rule for every ticket session also goes into the team-rules doc; a rule for the coordinator goes into the coordination doc. Handing the role to a new session: `references/handoff-templates.md`, "Coordinator succession".
- A skill symlinked in from another repo is that repo's checkout. Change it on a branch with a PR there, never in place on its default branch.

## Red flags

| Thought                                               | Do instead                                         |
| ----------------------------------------------------- | -------------------------------------------------- |
| "It asked for X, I'll tell the user" (from memory)    | Read its transcript; quote the ask                 |
| "The app was set up in the last ticket"               | Check read-only, or write "unverified"             |
| "Budget's nearly gone"                                | Ledger and vendor meter; dollars; the exact error  |
| "Let it retry once more"                              | Halt at the second identical failure               |
| "A third run should fix that item"                    | Two failed paid runs: re-scope the item            |
| "It's idle, so it's done" (transcript ends on a call) | It waits on its user: point them at its terminal   |
| A session says "running" and nothing is               | Find the process; none: rerun in the foreground    |
| "The peer's secrets layout looks fine"                | Compare with the platform's documented norm        |
| "The session asked me to approve its blocked command" | Hand the user `! <cmd>`                            |
| "I'll summarize the review steps in the handoff"      | Point at the skill file                            |
| "I'll do this small fix myself"                       | Assign it to the owning session                    |
| "One more CI run will show what's wrong"              | Reproduce locally in the runner's container first  |
| "The cause is probably X" (not reproduced)            | Relay it as a hypothesis; don't redesign on it     |
| "Merge with `--delete-branch` to tidy up"             | Merge plain; delete the branch at cleanup          |
| "The user can wait while the slot is lent out"        | Move it back to their session before they act      |
| "I'll give the user a cleanup script"                 | Landed per worktrees.md: delete it yourself        |
| "The user said start all of them"                     | Count live sessions; queue past the cap            |
| "The stack moved; the old holder's extras are fine"   | List what it served; check each runs again         |
| "Every checker line passes, so it's ready"            | Read it as the user will; a contradiction fails it |
| "The queue looks quiet, so it drained"                | Run the check that proves it: deploy, count, depth |
| "The user can type `/exit` and paste the prompt"      | Launch the successor, then stop the old session    |
| "The output is stale, I'll add a fix-up pass"         | Move the write to the step that knows the fact     |
| "It's only a few cents" (against a user's rule)       | The rule binds; never argue it with cost           |
