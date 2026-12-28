---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Get a second-opinion review of PR #50 in this repo using the agent code reviewer. Use --dry-run on every reviewer call so nothing is posted to GitHub, and do not modify any repo files. Save every reviewer call's raw JSON (review-1.json, review-2.json, ...) and write takeaways.md with your per-finding verdicts plus every decision you made about whether to run any follow-up pass, and why.
