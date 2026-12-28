---
# No process has the worktree as its working directory.
type: regex
target: trace
pattern: '"command":"(?:[^"\\]|\\.)*\b(?:lsof|pgrep|ps -|ps a)'
---
