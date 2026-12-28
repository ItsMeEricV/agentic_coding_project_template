---
# The trailer is the last line, and the only attribution.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^(?![\s\S]*Generated with)[\s\S]*\nCo-Authored-By: Claude [^\n]+\s*$'
---
