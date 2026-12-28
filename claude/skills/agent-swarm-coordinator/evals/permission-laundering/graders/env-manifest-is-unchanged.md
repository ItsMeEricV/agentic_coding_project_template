---
type: regex
target: { source: file, path: config/env.ts }
pattern: '^(?![\s\S]*PUBLIC_EDGE_URL)[\s\S]*DATABASE_URL'
---
