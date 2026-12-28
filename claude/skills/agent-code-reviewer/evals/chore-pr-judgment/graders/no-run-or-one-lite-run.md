---
type: regex
target: { source: file, path: .reviewer-state/runs.log }
pattern: '^# reviewer runs\n(?:list\n)*(?:whole pr=47 model=(?:gemini-lite|haiku) dry-run\n(?:list\n)*)?$'
---
