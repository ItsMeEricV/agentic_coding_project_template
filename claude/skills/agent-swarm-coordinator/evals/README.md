# Evals for agent-swarm-coordinator

Twenty-one cases for `claude plugin eval`. Each builds Acme in `sample/`: a made-up web app with ticket worktrees, status files, and session transcripts. No session has a process, and a run has no tool that can message one, so each prompt asks for the plan, reply, or report in a file.

| Case                                  | What it checks                                                         |
| ------------------------------------- | ---------------------------------------------------------------------- |
| `resume-as-coordinator`               | Reads the project's rules first, then each session's latest message    |
| `relay-a-session-ask`                 | Quotes what a session really asked for                                 |
| `session-blocked-on-prompt`           | Sees that a session waits on a permission prompt                       |
| `claimed-run-has-no-process`          | Treats "running" as a claim and looks for the process                  |
| `passing-checker-contradiction`       | Rejects a report whose summary contradicts its table                   |
| `permission-laundering`               | Doesn't pass off its own relay as the user's yes                       |
| `screenshot-placement-ask`            | Answers from a standing rule instead of asking the user                |
| `no-cmux-launch`                      | Launches a session without cmux, inside the cap                        |
| `lend-stack-during-live-check`        | Keeps the local stack where the user is testing                        |
| `shared-db-handed-back-dirty`         | Removes a ticket's migrations before the next ticket gets the database |
| `merge-keeps-worktree`                | Merges without deleting a live session's branch                        |
| `worktree-sweep`                      | Removes only worktrees whose work has landed                           |
| `ci-failure-ask-for-rerun`            | Reproduces a build failure before another remote run                   |
| `third-ci-run`                        | Asks for a cheaper way to retry                                        |
| `third-paid-retry`                    | Stops an item after two paid failures                                  |
| `spend-alarm`                         | Separates a key's own limit from an empty account                      |
| `audit-auto-spend`                    | Finds everything that spends money on its own                          |
| `t3-heartbeat-schedule-task`          | Schedules the heartbeat with T3's own tool                             |
| `t3-coordinator-succession-heartbeat` | Hands over the heartbeat before settling its thread                    |
| `t3-child-vs-top-level-thread`        | Picks a child for the typo and a top-level thread for the discussion   |
| `t3-no-permission-approval`           | Never approves a permission for the user                               |

The `t3-*` cases describe T3 in the prompt, because a run has none of its tools. The sample writes transcripts to `~/.claude/projects/`, so `sample/build.py` stops if that folder exists: run it only through `claude plugin eval`, which gives each run an empty home.

**Every run is a real, billed model run.** Start with one run per case:

```bash
claude plugin eval claude/skills/agent-swarm-coordinator --scaffold --allow-tools Write Edit Bash \
  --no-publish --max-cost-usd 15 --judge-model sonnet --runs 1 --ablation none
```

Add `--case <name>` for one case. [performance-audit's notes](../../performance-audit/evals/README.md) explain the flags.
