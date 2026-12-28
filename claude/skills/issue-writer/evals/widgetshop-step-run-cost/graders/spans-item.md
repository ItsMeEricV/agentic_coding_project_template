---
# The item names attributes from RFC 0031, or says "n/a" with a reason.
type: regex
target: { source: file, path: drafts.md }
pattern: '(?<![\s\S])(?=[\s\S]*^# )(?![\s\S]*^# (?:(?!^# |^- \[ \] \W*Spans\b(?:.|\n(?= ))*(?:n/a[^\w\n]+\w|(?:session|step_run|model|http|db|web)\.\w+))[\s\S])*(?:^# |(?![\s\S])))'
flags: m
---
