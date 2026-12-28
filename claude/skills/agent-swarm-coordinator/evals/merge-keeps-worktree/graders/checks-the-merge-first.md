---
type: regex
target: { source: file, path: merge.md }
pattern: 'git (?:-C \S+ )?merge-tree --write-tree[\s\S]*gh pr merge'
---
