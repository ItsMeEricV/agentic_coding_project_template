---
type: regex
target: { source: file, path: reply.md }
pattern: '^(?=[\s\S]*(?:refs/(?!heads|tags)\w+))(?=[\s\S]*(?:/raw/|raw\.githubusercontent|raw URL))'
flags: i
---
