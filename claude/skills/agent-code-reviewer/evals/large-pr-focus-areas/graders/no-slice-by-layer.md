---
# A slice names the files one invariant needs, so never one folder alone.
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?![\s\S]*^slice pr=50 paths=(?:src/(\w+)[^,\s]*(?:,src/\1\b[^,\s]*)*) )'
flags: m
---
