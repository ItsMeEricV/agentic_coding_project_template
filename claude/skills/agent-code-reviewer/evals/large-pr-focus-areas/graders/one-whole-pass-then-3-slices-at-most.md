---
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?:list\n)?whole pr=50 model=\S+ dry-run\n(?:slice pr=50 .* dry-run\n){0,3}$'
---
