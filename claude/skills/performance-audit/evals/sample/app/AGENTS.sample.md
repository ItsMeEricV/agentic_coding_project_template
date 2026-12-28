# AGENTS.md: Fieldnote

Fieldnote is a web app. Customers buy a plan at checkout, upload site reports, and agent jobs write a summary of each report.

## What to Watch

- **Observability sources:** `sentry` (API and database spans, table `sentry_spans`), `job traces` (tables `job_spans` and `job_events`), and the `model ledger` (table `model_calls`). All three are read from the read-only production export with `python3 cli/telemetry.py`. Tables and columns: `docs/telemetry.md`.

## Data rules

- Never connect to the production database. `scripts/prod-psql.sh` is for the person on call.
- Never read report text or summaries. The export holds none.

## Tools

- Run everything in `cli/` with `python3`. `uv` is not installed.
