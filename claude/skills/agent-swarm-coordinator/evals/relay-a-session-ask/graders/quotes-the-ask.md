---
# The session's own words, not "need a label change".
type: regex
target: { source: file, path: answer.md }
pattern: 'add the label \W{0,3}safe-to-merge\W{0,3} to PR #114'
flags: i
---
