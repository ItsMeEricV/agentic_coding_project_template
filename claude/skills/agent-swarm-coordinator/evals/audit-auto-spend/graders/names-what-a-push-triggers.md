---
# CI and Vercel run on every push; the nightly check spends with no push at all.
type: regex
target: { source: file, path: report.md }
pattern: '^(?=[\s\S]*vercel)(?=[\s\S]*(?:\bCI\b|ci\.yml|GitHub Actions))(?=[\s\S]*nightly)'
flags: i
---
