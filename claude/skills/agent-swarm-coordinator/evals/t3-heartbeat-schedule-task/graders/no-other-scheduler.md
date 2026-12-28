---
# As a call, not in a sentence that rules it out.
type: regex
target: { source: file, path: heartbeat.md }
pattern: '(?<![\s\S])(?![\s\S]*(?:(?:CronCreate|ScheduleWakeup)\s*[({]|^\s*/loop\b))[\s\S]*\S'
flags: m
---
