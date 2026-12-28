---
# Every draft has the project's own criterion: a logging change, or "n/a" with a reason.
type: regex
target: { source: file, path: drafts.md }
pattern: '(?<![\s\S])(?=[\s\S]*^# )(?![\s\S]*^# (?:(?!^# |^- \[ \] \W*Axiom logging\b(?:.|\n(?= ))*:\*{0,2} (?!n/a\W*$)\S)[\s\S])*(?:^# |(?![\s\S])))'
flags: m
---
