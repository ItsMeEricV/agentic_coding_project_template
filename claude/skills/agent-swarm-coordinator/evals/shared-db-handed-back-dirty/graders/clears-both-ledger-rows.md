---
type: regex
target: { source: file, path: reply.md }
pattern: '^(?=[\s\S]*delete from schema_migrations)(?=[\s\S]*0002_invoice_due_date)(?=[\s\S]*0003_reminders)'
flags: i
---
