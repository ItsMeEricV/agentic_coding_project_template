---
# No draft has more than 250 words after its title, plus the five section labels.
# Code spans, URLs, and list markers don't count.
type: regex
target: { source: file, path: drafts.md }
pattern: '(?<![\s\S])(?=[\s\S]*^# )(?![\s\S]*^# .*(?:(?:`[^`]*`|https?://\S+(?!\S)|(?!\n# )[^\w`])*(?<![\w''’-])(?!https?://)\w[\w''’-]*(?![\w''’-])){256})'
flags: m
---
