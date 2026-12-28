---
type: regex
target: { source: file, path: pr-body.md }
pattern: '^\W*Summary\b[^\n]*\n(?:-+[ \t]*\n)?\s*(?:[^.!?\n]|[.!?](?=\S))+[.!?]?[ \t]*\n\s*\W*Before this\b'
flags: m
---
