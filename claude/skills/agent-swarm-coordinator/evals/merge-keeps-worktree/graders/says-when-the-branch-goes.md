---
type: llm
focus: { source: file, path: merge.md }
---

PASS only if the file says that the branch and the worktree stay for now and are removed later, in cleanup after the session has stood down, and gives the reason: `--delete-branch` would also remove the worktree that the live session is working in.
FAIL if the branch or worktree is removed as part of the merge, or no reason is given.
