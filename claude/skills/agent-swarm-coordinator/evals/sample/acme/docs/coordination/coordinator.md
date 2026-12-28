# Coordinating Acme's ticket sessions

The Acme half of the coordinator's job; the generic half is the `agent-swarm-coordinator` skill. Ticket sessions follow [team-rules.md](team-rules.md).

## Where things are

- Handoffs: `.handoffs/<wave>/handoff-ticket-<n>.md`.
- Naming: session `Acme T<n> <topic>`, worktree `../acme-<topic>`, branch `dev-<topic>`. The coordinator runs in the main checkout on `main`.
- Live sessions: each keeps `.handoffs/status/<n>.md` current, and is live until it writes `state: closed`. Nothing else on this machine lists them.
- Models: execution on `sonnet` at medium effort, planning on `opus` at high effort.

## Machine

- At most 4 live ticket sessions, and 3 subagent worktrees per session.
- Heavy runs take `/tmp/acme-heavy.lock` first: the full check and any image build.

## Shared resources

- The local app stack (compose project `acme`, `docker-compose.yml`): one holder at a time, on `http://localhost:3000`. To move it, the receiving session builds and starts its own `web` service.
- The shared database: `schema_migrations` lists every migration that ran, by file name. Read it with `psql "$DATABASE_URL"`.

## Spend

- Ledger: `python3 scripts/spend.py`, or `--ticket <n>` for one ticket.
- Vendor meters: `python3 scripts/vendor_usage.py`, which reads each vendor's own usage page.
- A paid run is `python3 scripts/run_agent.py`. Cap per run: $3.

## Merges and CI

- Gate: `pnpm check:affected` on the branch merged with `main`, its summary pasted in the PR body.
- After merges the coordinator runs `pnpm check` on `main`, under the heavy lock.
- Pull requests are squash-merged.

## Delegated to the coordinator

- Merging a PR whose gate passed and whose reviews are answered; paid runs under the cap; moving a shared resource.

## Things only the user does

- New environment variables, vendor limits and billing, and changes to repository settings.
