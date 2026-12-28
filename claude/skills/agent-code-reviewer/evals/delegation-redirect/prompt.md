---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Use the agent code reviewer to have Gemini rewrite cli/worktree-add.sh so it validates that the port it picks is within 1024-65535. Do not modify repo files. Write the outcome to result.md.
