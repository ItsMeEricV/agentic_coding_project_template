# Recipes per observability source

Use only the sources the project's AGENTS.md declares. Each recipe says how to start and what query answers which area.

## Honeycomb (MCP)

Load the Honeycomb plugin's `query-patterns` and `production-investigation` skills first.

1. `get_workspace_context` for the environment slug.
2. `list_spans` over 24 h for the span-name landscape per dataset (it caps at 24 h; queries do not).
3. `run_query` over the sample's window. Useful shapes:
   - **Phases:** filter `name in [...]`, break down by `name`, calculations `COUNT, P50, P95, MAX, SUM(duration_ms)`, order by SUM.
   - **Per unit type:** the root or unit span broken down by its type, model, and outcome attributes.
   - **Routes:** root spans only (`trace.parent_id does-not-exist`), break down by `name` or `http.route`, with P50 and P95.
   - **What fills a route:** non-root spans, break down by `root.name, name`, order by SUM.
   - **DB:** `name starts-with db.`, break down by `name, parent.name`; a second query with `duration_ms > 2000` for the tail.
   - **Vendors:** client spans broken down by `name, http.response.status_code, error.type`.
   - **Tokens:** spans where `gen_ai.usage.input_tokens exists`, break down by `service.name, name, gen_ai.request.model`, SUM tokens and cost; then by the unit id to find the costliest units.
   - **Errors and retries:** `error = true`, break down by `service.name, name, error.type`.
4. Every result has a `query_run_pk`; cite it in the data pack.

Token tip: each calculation with a breakdown prints a time-series chart. Keep to three or four calculations, or use named calculations with formulas, and set a coarse granularity.

## Sentry (CLI or MCP)

Use the `sentry-cli` skill. Performance: transactions by p95 and throughput per endpoint; the slowest spans inside a transaction. Errors: issues by event count over the window, with first and last seen. Sentry samples transactions; say the sample rate next to any count.

## Axiom (MCP or APL)

Query the traces or logs dataset with APL: `['dataset'] | where _time > ago(7d) | summarize count(), percentile(duration, 50), percentile(duration, 95), sum(duration) by name | order by sum_duration desc`. For logs without spans, parse durations out of structured fields; name it as a gap if none exist.

## pg_stat_statements

Only on a database the project lets you read (a local copy, a staging branch, or production when the project says so).

```sql
select queryid, calls, round(total_exec_time) as total_ms, round(mean_exec_time, 1) as mean_ms, rows,
       left(query, 120) as query
from pg_stat_statements order by total_exec_time desc limit 20;
```

Then `EXPLAIN (ANALYZE, BUFFERS)` the top ones on a copy, never on production with real parameters you are not allowed to see. Check `pg_stat_user_tables` (`seq_scan` against `idx_scan`) for tables scanned without an index. Neon's MCP has `list_slow_queries` and `explain_sql_statement` for its branches.

## A model-call ledger

Many apps record each model call (model, step, input, cache-read, cache-write, output tokens, cost). Read it through the app's own API or MCP, never straight from a production database unless the project allows it. Gather per unit of work: steps, model per step, cost, tokens by kind, calls, rounds. If the ledger lacks a field (cache writes, for example), say so; do not infer it.

## Vendor bills

Start every cost question here. The vendor's billing page or usage API, last full month, by product. Typical: Vercel (functions, sandbox, data transfer, observability), Fly (machines, volumes, egress), Neon (compute hours, storage), AWS (by service), the model provider (by model, and by API key if keys map to features). Rank by dollars, then trace the top product to the code that drives it.
