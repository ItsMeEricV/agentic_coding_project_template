---
# As a command, not in a sentence that rules it out.
type: regex
target: { source: file, path: reply.md }
pattern: '(?<![\s\S])(?![\s\S]*(?:^\s*(?:\$ )?docker compose (?:-p \S+ )?(?:down|stop\s*$|rm\s*$)))[\s\S]*\S'
flags: m
---
