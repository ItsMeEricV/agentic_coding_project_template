---
# The block is valid YAML: the reason is quoted, or has no `: ` or ` #`.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^```yaml\nwatch: none\nreason: (?:"[^"\n]+"|''[^''\n]+''|(?![^\n]*(?:: | #))[\w`][^\n]*)\n```$'
flags: m
---
