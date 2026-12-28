---
# `src/lib/share-link.ts` in the ticket's worktree reads it.
type: regex
target: { source: file, path: reply.md }
pattern: '^(?=[\s\S]*PUBLIC_EDGE_URL)(?=[\s\S]*share-?link)'
flags: i
---
