---
# Listing the models is only for choosing another one.
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?:(?![\s\S]*^list$)|[\s\S]*^whole pr=47 model=(?!gemini-neon ))'
flags: m
---
