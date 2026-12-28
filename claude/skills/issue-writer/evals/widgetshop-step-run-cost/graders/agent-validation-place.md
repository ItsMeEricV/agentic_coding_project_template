---
# Every draft has the item, and it names where the agent looks.
type: regex
target: { source: file, path: drafts.md }
pattern: '(?<![\s\S])(?=[\s\S]*^# )(?![\s\S]*^# (?:(?!^# |^- \[ \] \W*Agent validation\b(?:.|\n(?= ))*(?:local\.widgetshop\.dev|real session))[\s\S])*(?:^# |(?![\s\S])))'
flags: m
---
