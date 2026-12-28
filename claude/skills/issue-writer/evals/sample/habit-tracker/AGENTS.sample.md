# AGENTS.md: Habit Tracker

Habit Tracker is a Next.js app in `web/`. Members add coached sessions to their plan. A session is live (it has a start time and may have a video call) or recorded.

## Issues

- **Tracker:** github example/habit-tracker
- **Agent validation:** in a browser on `example.local:$WEB_PORT` with the dev login; subdomain changes also on `<slug>.example.local`
- **Axiom logging:** a new server path or failure mode logs through `@/lib/logger` with fields queryable in `sample-logs`, or n/a
