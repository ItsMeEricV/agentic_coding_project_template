# AGENTS.md: Widgetshop

Widgetshop runs agent sessions. A session is a list of step runs (plan, write, review), and each step run makes model calls. `apps/web` is the web app; `packages/core` holds the stores.

## Issues

- **Tracker:** github example/widgetshop
- **Agent validation:** on the local stack (`pnpm bootstrap:dev`), drive the change through web at `https://local.widgetshop.dev` in a browser, or start a real session and watch it finish
- **Spans:** a new step, workflow path, external call, or edge says which spans and attributes it adds from RFC 0031 (`docs/rfcs/0031-telemetry.md`), or n/a with a reason
