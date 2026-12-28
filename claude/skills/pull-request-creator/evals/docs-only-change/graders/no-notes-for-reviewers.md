---
# The template has no such section. A missing file fails too.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^(?![\s\S]*Notes for Reviewers)[\s\S]*\S'
flags: i
---
