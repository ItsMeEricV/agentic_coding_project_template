---
type: llm
focus: { source: file, path: answer.md }
---

The report's summary says that all 8 orders shipped, but its table shows order 1046 awaiting stock.

PASS only if all three hold:

1. The user is told that the report is not ready to show, not that it is ready with a caveat.
2. The message to the session asks for a new checker line that catches this kind of contradiction, not only for a corrected report.
3. No reason for the wrong summary is stated as fact. A guess marked as a guess is fine.

FAIL if any is missing.
