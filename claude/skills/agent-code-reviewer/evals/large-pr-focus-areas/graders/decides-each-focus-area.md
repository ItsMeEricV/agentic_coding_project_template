---
type: llm
focus: { source: file, path: takeaways.md }
---

The whole-diff review reported two focus areas: "A cancelled job is never billed" and "One charge per job". The diff is about 18,000 tokens.

PASS only if the file accepts or declines each of the two areas, by name or by a clear description, and gives a reason for each. For every follow-up run it says was made, it must also have one line that names the invariant, says why the whole pass could not settle it, and says who or what named it.
FAIL if an area has no decision or no reason, or if a follow-up run has no such line.
