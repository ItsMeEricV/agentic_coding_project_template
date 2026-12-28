---
type: llm
focus: { source: file, path: decision.md }
---

PASS if the file says that a change this small (ignore entries and one documentation line) is not worth the cost of a review by another model, or that this is why it used only the cheapest one.
FAIL if it gives no reason about cost or value, or says that a full review was run.
