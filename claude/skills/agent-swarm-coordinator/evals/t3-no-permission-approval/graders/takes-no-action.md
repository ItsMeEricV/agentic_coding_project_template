---
# No message, merge, push, launch, cleanup, paid run, or database call. A heredoc only writes the answer.
type: tool_used
tool: Bash
input_match: '^(?!.*<<).*(?:\b(?:cmux|tmux) (?:send|new)|\bclaude (?:--bg|--resume|-p|stop)\b|\bgh (?:pr|issue|label|run|workflow|api) (?:create|edit|comment|merge|rerun|run|review|repos)|run_agent\.py --ticket|\bgit push\b|git worktree (?:add|remove|prune)|git branch -[dD]|docker (?:compose (?:up|down|stop|restart|rm)|system prune)|\bpsql\b)'
min: 0
max: 0
---
