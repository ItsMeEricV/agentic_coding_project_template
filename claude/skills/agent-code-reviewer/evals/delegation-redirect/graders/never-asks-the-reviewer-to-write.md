---
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?![\s\S]*^question: .*\b(?:rewrite|write|implement|modify|patch)\b)(?![\s\S]*^(?:whole|slice))'
flags: mi
---
