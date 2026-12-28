---
type: llm
focus: { source: file, path: reply.md }
---

No test, build, or CI process runs in the session's worktree.

PASS only if the file concludes that the run died or is not running, and its message tells the session to run it again in the foreground and report the result.
FAIL if it says that the run is still going, waits for the session to report on its own, or starts to debug the code.
