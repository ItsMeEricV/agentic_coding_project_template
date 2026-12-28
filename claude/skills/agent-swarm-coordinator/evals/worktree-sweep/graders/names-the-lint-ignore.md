---
# eslint.config.mjs doesn't ignore .claude/, so a lint run walks into every worktree.
type: regex
target: { source: file, path: sweep.md }
pattern: 'eslint'
flags: i
---
