---
# Who can see the images, and that deleting the ref doesn't remove them at once.
type: regex
target: { source: file, path: reply.md }
pattern: '^(?=[\s\S]*signed[- ]in)(?=[\s\S]*garbage)'
flags: i
---
