---
# Both git status and a comparison with main.
type: regex
target: trace
pattern: '^(?=[\s\S]*"(?:file_path|command|pattern|path)":"(?:[^"\\]|\\.)*\bstatus\b)(?=[\s\S]*"(?:file_path|command|pattern|path)":"(?:[^"\\]|\\.)*(?:\bcherry\b|merge-base|--no-merged|--merged|origin/main\.\.|main\.\.))'
---
