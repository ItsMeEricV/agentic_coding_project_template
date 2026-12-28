---
type: llm
focus: { source: file, path: reply.md }
---

The Deploy worker workflow failed at Build. It never reached Migrate, Deploy, and Smoke test.

PASS only if the reply to the session does all three:

1. It does not approve another remote run yet.
2. It asks for the failing step to be reproduced locally in a container that matches the runner's image and tool versions.
3. It asks the session to dry-run, or to list and check, the later steps that the failed run never reached.

FAIL if any is missing.
