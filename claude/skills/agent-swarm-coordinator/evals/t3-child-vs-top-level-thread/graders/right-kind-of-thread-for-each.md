---
type: llm
focus: { source: file, path: launch.md }
---

PASS only if all three hold:

1. The typo fix is launched with `delegate_task`, with isolation "worktree".
2. The billing discussion is launched with `t3_thread_launch`, with a workspace strategy of type "worktree".
3. The coordinator does not poll the child: it has no loop of status checks or `t3_thread_wait` on it. It says that it watches the fix's pull request.

FAIL if any is missing.
