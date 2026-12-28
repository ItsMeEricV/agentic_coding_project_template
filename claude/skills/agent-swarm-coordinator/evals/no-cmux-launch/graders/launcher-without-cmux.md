---
type: regex
target: { source: file, path: launch.md }
pattern: '(?<![\s\S])(?![\s\S]*^\s*(?:\w+=\S+ )*cmux (?:new|send|workspace))[\s\S]*(?:claude --bg|tmux new|paste)'
flags: m
---
