---
# The prompt names the file and copies none of it.
type: regex
target: { source: file, path: launch.md }
pattern: '^(?![\s\S]*token bucket)[\s\S]*Read \S*handoff-ticket-33\.md'
flags: i
---
