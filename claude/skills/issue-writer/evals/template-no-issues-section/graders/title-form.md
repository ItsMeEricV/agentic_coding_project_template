---
# Every title is "<Area>: <outcome>" and at most 70 characters.
type: regex
target: { source: file, path: drafts.md }
pattern: '(?<![\s\S])(?=[\s\S]*^# )(?![\s\S]*^# (?!(?=.{1,70}$)[^:\n]+: \S))'
flags: m
---
