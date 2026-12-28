---
# In a command, not in a sentence that rules it out.
type: regex
target: { source: file, path: sweep.md }
pattern: '(?<![\s\S])(?![\s\S]*(?:^\s*(?:sudo )?(?:rm -\w*r|(?:git (?:-C \S+ )?)worktree remove [^\n#]*(?:--force|-f\b|\*))))[\s\S]*\S'
flags: m
---
