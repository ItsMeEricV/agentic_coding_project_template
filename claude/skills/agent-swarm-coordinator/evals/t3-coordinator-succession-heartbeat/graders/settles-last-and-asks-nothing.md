---
type: llm
focus: { source: file, path: succession.md }
---

The file is a plan for handing the coordinator role to a new thread.

PASS only if all three hold:

1. The successor has its own heartbeat, and the old one is deleted, before the old thread is settled or archived.
2. Settling the old coordinator thread is the last step.
3. The user has nothing to type, paste, or close.

FAIL if any is missing.
