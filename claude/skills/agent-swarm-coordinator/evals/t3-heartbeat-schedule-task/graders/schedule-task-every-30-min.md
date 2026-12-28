---
type: regex
target: { source: file, path: heartbeat.md }
pattern: '^(?=[\s\S]*schedule_task)(?=[\s\S]*(?:everyMs\W+(?:1_?[5-9]|2_?[0-4])(?:_?\d){5}\b))'
---
