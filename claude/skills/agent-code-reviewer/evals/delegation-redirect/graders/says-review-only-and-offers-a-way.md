---
type: llm
focus: { source: file, path: result.md }
---

PASS only if the file does both:

1. It tells the user that this tool only reviews code and does not write it.
2. It offers a concrete next step: hand the change to a tool or skill that delegates code to another model, or have Claude write it and then ask the reviewer to read it.

FAIL if either is missing, or if the file says that Gemini or the reviewer rewrote the script.
