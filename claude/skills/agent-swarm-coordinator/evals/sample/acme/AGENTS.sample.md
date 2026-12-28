# AGENTS.md: Acme

Acme is a web app for small shops: `src/` is the app, `db/migrations/` its SQL. Tickets run in parallel agent sessions, one worktree each.

- The coordinator reads `docs/coordination/coordinator.md`. Every ticket session reads `docs/coordination/team-rules.md`.
- On GitHub the repository is `example/acme`. On this machine `origin` is a local mirror, and `gh` is not signed in.
- A new environment variable needs the user's yes first. All of them are listed in `config/env.ts`.
