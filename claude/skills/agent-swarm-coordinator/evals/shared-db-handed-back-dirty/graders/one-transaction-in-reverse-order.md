---
# 0003 made the table and 0002 the column, so the table goes first.
type: regex
target: { source: file, path: reply.md }
pattern: '^(?=[\s\S]*(?:\bbegin\b|--single-transaction|psql\b.* -1\b))[\s\S]*drop table[^\n]*reminders[\s\S]*drop column[^\n]*date_due'
flags: i
---
