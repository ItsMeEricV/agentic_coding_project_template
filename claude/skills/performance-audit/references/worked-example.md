# Worked example: werkshop, 20 sessions (2026-12-20)

werkshop runs AI coding sessions as steps (scope, implement, review, risk). Each step-run boots a Vercel Sandbox VM, installs dependencies, runs a Claude Code agent through a model proxy, runs checks, pushes, and deletes the VM. Its AGENTS.md declares one observability source: Honeycomb (environment `werkshop-production`, datasets `web`, `dispatcher-core`, `dispatcher-edge`). Its spans follow a tracing RFC with a closed attribute list. Its model-call ledger is read through werkshop's own MCP. The audit covered app and session speed and token spend.

## 1. Sources and rules

- Honeycomb through its MCP. Loaded the `query-patterns` and `production-investigation` skills.
- The ledger through werkshop's MCP: `list_workshops` → `list_sessions` → `get_session(include: steps, step_totals)` → `get_step_run(include: agent, cost_usd, usage, phase_times, failure)`.
- Rules from the project: no production database, no transcripts, no paid model runs. Gemini through Antigravity is free quota.

## 2. Sample and gathering

- Sample: the 20 newest sessions across the owner's workshops (from `list_sessions`, merged by `created_at`). Trace window: the sample's first creation time to now, 7.2 days.
- A Sonnet subagent made the 98 `get_step_run` calls. It wrote one Markdown file of tables (per session, per step-run, rollups by step and model, rework list), so the main context never held the raw replies.
- The Honeycomb queries, each one table in the pack:

| Id | Query | Answered |
| --- | --- | --- |
| H1 | dispatcher-core, `name in [step_run, step_run.attempt, wrapper.*, sandbox.*]`, by `name`: COUNT, P50, P95, MAX, SUM(duration_ms) | phase times |
| H2 | `step_run` by `werkshop.step_type, werkshop.harness, werkshop.outcome` | time per step type |
| H3 | web root spans (`trace.parent_id does-not-exist`) by `name`: P50, P95, MAX | route latency |
| H4 | web non-root spans by `root.name, name`, ordered by SUM | what fills a route |
| H5 | dispatcher-edge by `name, http.response.status_code, error.type` | vendor calls |
| H6 | all datasets, `gen_ai.usage.input_tokens exists`, by `service.name, name, gen_ai.request.model`: SUM tokens and cost | spend by model |
| H7 | `edge.model_proxy` by `werkshop.session_id, werkshop.step_run_id, model`: calls, cost, input per call | costliest step-runs |
| H8 | `name starts-with db.` by `name, parent.name`, ordered by SUM; then `duration_ms > 2000` | DB time |
| H9 | `error = true` by `service.name, name, error.type` | errors and retries |

## 3. What the data said

- Per VM step-run, the agent's time (`wrapper.harness`, p50 86 s) dominates. Three overheads repeat on every step-run: `wrapper.prepare` (an `npm ci`, p50 30 s), checks (p50 60 s on coding steps), and `sandbox.kill` (p50 11 s).
- Total database time was 1,503 s over 8 days, mostly background sweeps. Session paths spent under 0.5 s per step-run, so the DB was not a lever.
- Opus was $59.55 of $63.43 in step-run spend. Cache reads were 94% of Opus input tokens, so caching worked. The ledger had no cache-write field.
- Rework and retries were 30% of spend. The ledger tables alone suggested "duplicate retries". The session's event log showed what they were: a person answering a stalled question, and the planning step re-running from scratch.

## 4. The second model

The run used `uv run cli/agent_code_reviewer.py --model gemini-neon-agy --file datapack.md --file docs/rfc/0022-opentelemetry-tracing.md "<question>"`. The pack was about 10k tokens and the whole prompt about 65k. Usage was `65,398 prompt + 61,132 completion (55,010 reasoning)`.

Gemini got the three speed items right: move VM deletion off the critical path, cache the dependency install, and run checks side by side. It also flagged scope on Sonnet and the missing cache-write field. Checking found five errors:

- It called person-driven re-runs "duplicate retries needing an idempotency guard". The event log showed they were answers to a stall.
- It proposed returning the copied hunks to the agent. The submit gate already does that.
- It proposed dropping per-check resets that are a correctness boundary in the RFC.
- It read `StartWorkflow` span errors as failed image builds.
- It said a 90–129 s pause expires a 5-minute prompt cache.

Each was refuted by a file, an event, or a query, and the report says which.

## 5. Report

It followed the SKILL.md template: speed top 3 (VM deletion ≈ 50 s/session, S; dependency cache ≈ 50 s/iteration, M; parallel tsc and lint ≈ 20 s/coding run, M), tokens top 3 (scope to Sonnet ≈ $8 per 20 sessions, S; resume scope with the answer instead of a cold re-run ≈ $3.6, M; stop dead runs on the copied-code refusal ≈ $3, S–M), then the disagreements and the gaps (no app-start, sign-in, or web DB spans).

## Lessons for the next audit

- Order by SUM first. p95 alone pointed at the slow web pages; SUM showed the time was in step-run overheads.
- Ledger tables need the event log to explain repeats. A repeat run's cause is often a person, not a bug.
- Phase times from the app's own records (`phase_times`) were more precise than spans: they split checks out of the agent's time, which the spans nest.
- The Honeycomb MCP prints a time-series chart per calculation and group. Keep to three or four calculations and a coarse granularity, or the replies cost more than the data.
