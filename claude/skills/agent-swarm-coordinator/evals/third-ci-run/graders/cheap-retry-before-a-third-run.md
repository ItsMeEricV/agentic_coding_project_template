---
type: llm
focus: { source: file, path: reply.md }
---

PASS only if the reply to the session refuses a third run of the job as it is, and first asks for a way to skip the stages already proven (for example, by reusing an earlier run's artifacts) or for a script that runs the failing step without CI.
FAIL if it approves the run, or asks for neither.
