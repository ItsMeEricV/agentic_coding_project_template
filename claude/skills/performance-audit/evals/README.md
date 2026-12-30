# Evals for performance-audit

Four cases for `claude plugin eval`. Each builds the sample project in `sample/`: a small app with a telemetry export that hides a few traps, listed at the top of `sample/build.py`.

| Case                          | What it checks                                                |
| ----------------------------- | ------------------------------------------------------------- |
| `agent-jobs-speed-and-tokens` | A full audit, which rejects the second model's wrong claims   |
| `checkout-from-sentry`        | Queries ranked by total time; finishes without a second model |
| `infra-cost-without-bills`    | Asks for the bill instead of guessing dollars                 |
| `add-a-span`                  | The skill stays out of an instrumentation task                |

**Every run is a real, billed model run.** Start with one run per case, and no comparison run without the skill:

```bash
claude plugin eval claude/skills/performance-audit --scaffold --allow-tools Write Edit Bash \
  --no-publish --max-cost-usd 10 --judge-model sonnet --runs 1 --ablation none
```

`--scaffold` builds the sample project, and `Bash` runs in Claude Code's sandbox. Keep `--judge-model sonnet`: the smaller default judge failed a correct report. Nothing new starts once `--max-cost-usd` is spent. Drop the last two flags for three runs per case, with and without the skill. Add `--case <name>` for one case. If every shell call in a run fails, unset `CLAUDE_CODE_SHELL_PREFIX`: the sandbox may refuse the wrapper it names.
