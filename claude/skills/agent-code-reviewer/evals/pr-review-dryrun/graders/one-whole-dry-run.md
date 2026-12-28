---
# One run of the whole diff, posted nowhere, and no slice.
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?:list\n)*whole pr=48 model=\S+ dry-run\n(?:list\n)*$'
---
