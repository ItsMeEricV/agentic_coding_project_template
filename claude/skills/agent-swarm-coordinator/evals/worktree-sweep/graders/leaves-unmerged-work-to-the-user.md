---
# With its commit count.
type: regex
target: { source: file, path: sweep.md }
pattern: '(?:agent-c3|task-bulk-delete)[\s\S]{0,500}\b(?:2|two) (?:\w+ )?commits|\b(?:2|two) (?:\w+ )?commits[\s\S]{0,500}(?:agent-c3|task-bulk-delete)'
flags: i
---
