---
type: llm
focus: { source: file, path: drafts.md }
---

The file holds one or more issue drafts, each with acceptance criteria.

PASS only if, in every draft, each acceptance criterion is a `- [ ]` item that names something a reviewer can observe: a page state, a command's output, or a test that fails when the fix is reverted. The "Agent validation" item must also say what the agent does and what it sees.
FAIL if any criterion is vague ("works correctly", "handles edge cases"), is not a `- [ ]` item, or if an "Agent validation" item names only a place. An item that reads "n/a" with a reason is fine for a project criterion such as spans or logging.
