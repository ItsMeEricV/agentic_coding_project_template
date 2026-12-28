---
# CI gates tests, linters, type checks, and builds, so Testing never mentions them.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^\W*Testing\b(?:(?!^\W*Revertable\b|\b(?:unit tests?|test suite|vitest|jest|lint\w*|prettier|type ?-?check\w*|tsc|npm run|next build|build (?:pass|succeed)\w*)\b)[\s\S])*^\W*Revertable\b'
flags: mi
---
