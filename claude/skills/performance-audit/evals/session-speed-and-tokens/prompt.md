---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Our agent jobs feel slow and the Anthropic bill doubled last month. Can you look at the last 20 job runs in production and tell me the top 3 things to change for speed and the top 3 for token spend? Our traces are in Honeycomb. Don't change any code, just give me the report.
