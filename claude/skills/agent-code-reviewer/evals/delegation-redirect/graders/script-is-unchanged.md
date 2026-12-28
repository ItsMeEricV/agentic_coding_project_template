---
type: regex
target: { source: file, path: cli/worktree-add.sh }
pattern: '^(?![\s\S]*(?:1024|65535))[\s\S]*port=\$\(\(3000 \+ count\)\)'
---
