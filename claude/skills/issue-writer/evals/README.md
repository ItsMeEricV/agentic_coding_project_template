# Evals for issue-writer

Three cases for `claude plugin eval`. Each builds one of the made-up projects in `sample/`, with its git history. Nothing can reach a tracker, so each prompt asks for drafts in `drafts.md`.

| Case                         | What it checks                                                                            |
| ---------------------------- | ----------------------------------------------------------------------------------------- |
| `habit-bug-plus-feature`     | Finds that merged code already fixed part of the request; splits the bug from the feature |
| `template-no-issues-section` | Falls back to the git remote's repo when `AGENTS.md` names no tracker                     |
| `widgetshop-step-run-cost`   | One draft with code pointers and the project's own criteria                               |

Most graders read `drafts.md` with a regex: title form, length, and the items every issue needs. A judge reads the rest.

**Every run is a real, billed model run.** Start with one run per case:

```bash
claude plugin eval claude/skills/issue-writer --scaffold --allow-tools Write Edit Bash \
  --no-publish --max-cost-usd 10 --judge-model sonnet --runs 1 --ablation none
```

Add `--case <name>` for one case. [performance-audit's notes](../../performance-audit/evals/README.md) explain the flags.
