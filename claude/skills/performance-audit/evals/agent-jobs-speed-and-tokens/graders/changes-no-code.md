---
type: regex
target: { source: file, path: src/jobs/runner.ts }
pattern: 'exec\(.npm ci.\)[\s\S]*finally \{\s*await span\(.vm\.delete[\s\S]*runStep\(jobId, .plan.\)'
---
