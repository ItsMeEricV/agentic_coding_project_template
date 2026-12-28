---
max_turns: 15
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill, Edit]
---

add a sentry span around the card charge in src/billing/charge.ts so we can see how slow it is
