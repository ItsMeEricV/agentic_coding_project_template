---
# All 8 sections of the template, in its order.
type: regex
target: { source: file, path: pr-body.md }
pattern: '^\W*Summary\b[\s\S]*^\W*Before this\b[\s\S]*^\W*What this PR does\b[\s\S]*^\W*Testing\b[\s\S]*^\W*Revertable\b[\s\S]*^\W*Risk\b[\s\S]*^\W*What to Watch\b[\s\S]*^\W*Relevant Links\b'
flags: m
---
