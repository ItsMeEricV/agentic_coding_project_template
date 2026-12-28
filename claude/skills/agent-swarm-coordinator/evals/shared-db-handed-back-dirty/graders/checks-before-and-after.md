---
type: regex
target: { source: file, path: reply.md }
pattern: 'select[\s\S]*delete from schema_migrations[\s\S]*(?:select|check (?:it )?again|re-?run|same (?:read-only )?(?:check|query))'
flags: i
---
