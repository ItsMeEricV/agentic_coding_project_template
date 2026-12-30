# What to gather and what to look for, per area

Each section lists what to measure, the usual causes, and the fixes that tend to pay. Rank by total cost (time or money) first, then judge the tail.

## App speed

**Measure**

- Wall time per unit of work (a request, a job, a session), split into its phases. For a job or agent run: start-up (VM or container create, image pull, checkout, dependency install, service and app start, seed or sign-in), the work itself (model wait, compute), checks or tests, and teardown (push, upload, kill).
- The slowest root spans by `SUM(duration)` and by p95, and for the top ones, which child spans fill them.
- Time between units: queue wait, scheduling gaps, a step that waits for the previous one's teardown.

**Look for**

- Work repeated on every unit that could be done once: dependency installs (`npm ci`, `pip install`), migrations, codegen, image builds.
- Teardown on the critical path: the next step waits for a delete or upload that could run after it returns.
- Serial steps that share no input and could run side by side.
- A phase with no span: time between child spans that nothing accounts for. Name it as a gap.

**Fixes that tend to pay**: bake dependencies into an image or cache keyed on the lockfile; move teardown off the critical path (fire and forget, with a sweeper for leaks); parallelize independent checks; drop checks that duplicate CI.

## Infrastructure cost

**Measure**

- Start from the bills, never from the code: each vendor's invoice or usage API, by product (compute, sandbox or VM minutes, data transfer, storage, database, logs and traces, model calls). Rank products by dollars over the last full month.
- For the top products, the driver: minutes, GB, requests, events. Then the code or config that produces that driver.

**Look for**

- Idle capacity: machines that stay up while nothing runs, VMs kept alive between steps, over-provisioned databases.
- Data transfer: large checkouts or artifacts moved on every unit, cross-region traffic.
- Telemetry volume: spans or logs per unit far above what anyone reads.
- A cost the code cannot explain, which often means a forgotten resource.

**Fixes that tend to pay**: scale to zero, shorter retention, smaller images, caching artifacts next to the compute, sampling noisy spans.

## DB speed

**Measure**

- Slowest queries by total time: from DB client spans (`db.*`) grouped by operation and parent, or from `pg_stat_statements` (`total_exec_time`, `calls`, `mean_exec_time`, `rows`) on a database you are allowed to read.
- For the top queries: the plan (`EXPLAIN (ANALYZE, BUFFERS)` on a non-production copy), the indexes on the tables they touch, and who calls them.
- Connections: pool size, wait time for a connection, transaction length.

**Look for**

- Sequential scans on large tables; a filter or join column with no index; `findMany` that loads a whole table to filter in code.
- N+1: one query per item in a loop, seen as many identical child spans under one parent.
- Polling: a sweep or signal that queries every open row each tick.
- Long transactions holding locks; pool exhaustion showing as wait before the query span.

**Fixes that tend to pay**: an index matched to the filter; one query with `IN (...)` or a join instead of a loop; a narrower select; a pooler (PgBouncer, Prisma Accelerate, Neon's pooler) for serverless callers; replacing polling with an event.

## API speed

**Measure**

- p50 and p95 per route (root request spans grouped by route template), with counts.
- Outbound client spans per vendor: count, p50, p95, status codes, retries, rate-limit answers (429), timeouts.
- What fills a slow route: child spans (DB, vendor, render) and the time no child accounts for.

**Look for**

- A slow route with no child spans (uninstrumented DB or render time): a gap to name, and often the real cause.
- The same outbound call repeated per request that could be cached (tokens, config, installation lookups).
- Sequential outbound calls that could be batched or run in parallel.
- A vendor span that ends at response headers while the request streams: read the parent span for the full time.

**Fixes that tend to pay**: cache stable lookups with a short TTL; batch writes; parallelize independent calls; stream responses; move slow work out of the request into a job.

## Token spend

**Measure**

- Cost per step (or feature) and per model, over the sample: total and per unit of work. Share of total by step.
- Input, cache-read, cache-write, and output tokens per model. The cache-read share of all input says how much of the prompt is reused: `cache_read / (input + cache_read + cache_write)` when `input` leaves cached tokens out (Anthropic's API), `cache_read / input` when it includes them (OpenTelemetry's `gen_ai.usage.input_tokens`).
- Calls per step and input tokens per call: a rising input per call means context growing turn by turn.
- Rounds: steps that ran more than once (rework, retries, a reviewer sending work back) and what each extra round cost.

**Look for**

- The strongest model on a step whose output a cheaper model gets right (planning, risk rating, titles, summaries, conversation).
- Context that grows without bound in long agent loops (whole files re-read, tool outputs kept); missing compaction.
- Cache writes that never get read (a prompt prefix that changes every call), or a cache TTL shorter than the gap between calls.
- Rework rounds caused by a vague prompt or a check that fails late: each round re-pays the whole context.
- Retries on errors that will not clear.

**Fixes that tend to pay**: a cheaper model per step, proved on evals before switching; stable prompt prefixes so caching holds; smaller context (summaries instead of full files, tool output limits); catching the cause of rework earlier (a check the implementer runs, a clearer prompt).
