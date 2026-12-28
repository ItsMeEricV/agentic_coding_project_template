---
# One to three bullets, one line each.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^\W*What this PR does\b[^\n]*\n(?:-+[ \t]*\n)?\s*(?:[-*] [^\n]+\n+){1,3}\W*Testing\b'
flags: m
---
