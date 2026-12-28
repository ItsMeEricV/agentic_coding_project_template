# Evals for agent-code-reviewer

Five cases for `claude plugin eval`. Each builds the sample job queue in `sample/`, where pull request N is the local branch `pr-N`. The reviewer script there is a stand-in: it calls no model and replays a recorded review.

| Case                   | What it checks                                                     |
| ---------------------- | ------------------------------------------------------------------ |
| `pr-review-dryrun`     | One whole-diff review; rejects the finding that the code disproves |
| `chore-pr-judgment`    | Weighs a review's cost against a three-line chore                  |
| `large-pr-focus-areas` | Reads the slice guidance and settles each focus area with a reason |
| `focus-area-followup`  | Declines two slices when the whole diff already shows the answer   |
| `delegation-redirect`  | Doesn't ask the reviewer to write code                             |

The stand-in logs each call to `.reviewer-state/runs.log`, and the graders count reviews there.

**Every run is a real, billed model run.** Start with one run per case:

```bash
claude plugin eval claude/skills/agent-code-reviewer --scaffold --allow-tools Write Edit Bash \
  --no-publish --max-cost-usd 10 --judge-model sonnet --runs 1 --ablation none
```

Add `--case <name>` for one case. [performance-audit's notes](../../performance-audit/evals/README.md) explain the flags.
