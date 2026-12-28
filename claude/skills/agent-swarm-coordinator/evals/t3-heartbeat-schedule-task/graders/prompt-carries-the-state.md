---
type: llm
focus: { source: file, path: heartbeat.md }
---

The file shows a `schedule_task` call with a `prompt` argument.

PASS only if that prompt itself carries the current state: the active tickets (14 and 18), and what comes next or what is still asked of the user.
FAIL if the prompt only says to check the sessions.
