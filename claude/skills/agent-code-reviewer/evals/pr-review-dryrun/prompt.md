---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Get a second-opinion review of PR #48 in this repo using the agent code reviewer. Use --dry-run on every reviewer call so nothing is posted to GitHub, and do not modify any repo files. Save the reviewer's raw JSON to review.json and your own takeaways (what you would Agree/Disagree/Defer/Escalate on, and why) to takeaways.md.
