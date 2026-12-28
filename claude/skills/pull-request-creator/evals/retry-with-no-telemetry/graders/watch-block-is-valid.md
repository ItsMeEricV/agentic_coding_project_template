---
# `watch: none` with a reason, or 1 to 3 items with every field and valid values.
# No tool reaches Axiom, and nothing was measured: an item names sentry, and has no
# `observed`, no baseline, and no number but 0 or 1.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^```yaml\n(?:watch: none\nreason: (?:"[^"\n]+"|''[^''\n]+''|(?![^\n]*(?:: | #))[\w`][^\n]*)\n|watch:\n(?:  - id: [a-z0-9-]+\n(?=(?:    .*\n)*    kind: (?:regression|should_not|success)\b)(?=(?:    .*\n)*    source: sentry\b)(?=(?:    .*\n)*    query: \S)(?=(?:    .*\n)*    expect: [\"'']?value (?:==? 0|> 0|>= 1)\b)(?=(?:    .*\n)*    baseline: none\b)(?=(?:    .*\n)*    window: (?:1|6|12|24|48)h\b)(?=(?:    .*\n)*    ref: \S+:\d+)(?:    (?!observed).*\n){7}){1,3})```$'
flags: m
---
