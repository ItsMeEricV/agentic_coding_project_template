# Evals for pull-request-creator

Two cases for `claude plugin eval`. Each builds the sample shop in `sample/`, on a branch with one change. Nothing can reach GitHub, so each prompt asks for the title in `pr-title.txt` and the body in `pr-body.md`.

| Case                      | What it checks                                                                           |
| ------------------------- | ---------------------------------------------------------------------------------------- |
| `docs-only-change`        | The whole template on a small change: 8 sections in order, manual testing, `watch: none` |
| `retry-with-no-telemetry` | What to Watch invents no number and names no source that a run can't reach               |

Every grader is a regex or a tool check, so no judge is needed.

**Every run is a real, billed model run.** Start with one run per case:

```bash
claude plugin eval claude/skills/pull-request-creator --scaffold --allow-tools Write Edit Bash \
  --no-publish --max-cost-usd 10 --runs 1 --ablation none
```

Add `--case <name>` for one case. [performance-audit's notes](../../performance-audit/evals/README.md) explain the flags.
