# Worked example: an agent platform, 20 sessions

The app runs AI coding sessions as steps (plan, implement, review). Each step-run boots a VM, installs dependencies, runs a coding agent through a model proxy, runs checks, pushes, and deletes the VM. Its AGENTS.md declares one observability source: Honeycomb (a production environment with datasets `web`, `worker-core`, `worker-edge`). Its spans follow a tracing RFC with a closed attribute list. Its model-call ledger is read through the app's own MCP. The audit covered app and session speed and token spend. Names are changed, and spend is given as shares.

## 1. Sources and rules

- Honeycomb through its MCP. Loaded the `query-patterns` and `production-investigation` skills.
- The ledger through the app's MCP: list the sessions → get one session with its steps and totals → get each step-run with its cost, usage, phase times, and failure.
- Rules from the project: no production database, no transcripts, no paid model runs. The second model ran on free quota.

## 2. Sample and gathering

- Sample: the 20 newest sessions across the owner's workspaces, merged by creation time. Trace window: the sample's first creation time to now, about a week.
- A cheap subagent made the 98 step-run calls. It wrote one Markdown file of tables (per session, per step-run, rollups by step and model, rework list), so the main context never held the raw replies.
- The Honeycomb queries, each one table in the pack:

| Id  | Query                                                                                                                 | Answered            |
| --- | --------------------------------------------------------------------------------------------------------------------- | ------------------- |
| H1  | worker-core, `name in [step_run, step_run.attempt, agent.*, vm.*]`, by `name`: COUNT, P50, P95, MAX, SUM(duration_ms) | phase times         |
| H2  | `step_run` by `app.step_type, app.agent, app.outcome`                                                                 | time per step type  |
| H3  | web root spans (`trace.parent_id does-not-exist`) by `name`: P50, P95, MAX                                            | route latency       |
| H4  | web non-root spans by `root.name, name`, ordered by SUM                                                               | what fills a route  |
| H5  | worker-edge by `name, http.response.status_code, error.type`                                                          | vendor calls        |
| H6  | all datasets, `gen_ai.usage.input_tokens exists`, by `service.name, name, gen_ai.request.model`: SUM tokens and cost  | spend by model      |
| H7  | `edge.model_proxy` by `app.session_id, app.step_run_id, model`: calls, cost, input per call                           | costliest step-runs |
| H8  | `name starts-with db.` (the app's own prefix) by `name, parent.name`, ordered by SUM; then `duration_ms > 2000`       | DB time             |
| H9  | `error = true` by `service.name, name, error.type`                                                                    | errors and retries  |

## 3. What the data said

- Per step-run, the agent's own time (p50 86 s) dominates. Three overheads repeat on every step-run: the dependency install (an `npm ci`, p50 30 s), checks (p50 60 s on coding steps), and VM deletion (p50 11 s).
- Total database time was 1,503 s over the window, mostly background sweeps. Session paths spent under 0.5 s per step-run, so the DB was not a lever.
- The largest model was 94% of step-run spend. Cache reads were 94% of its input tokens, so caching worked. The ledger had no cache-write field.
- Rework and retries were 30% of spend. The ledger tables alone suggested "duplicate retries". The session's event log showed what they were: a person answering a stalled question, and the planning step re-running from scratch.

## 4. The second model

The run gave `cli/agent_code_reviewer.py` the data pack and the tracing RFC as `--file`s. The pack was about 10k tokens and the whole prompt about 65k. Usage was `65,398 prompt + 61,132 completion (55,010 reasoning)`.

It got the three speed items right: move VM deletion off the critical path, cache the dependency install, and run checks side by side. It also flagged planning on a cheaper model and the missing cache-write field. Checking found five errors:

- It called person-driven re-runs "duplicate retries needing an idempotency guard". The event log showed they were answers to a stall.
- It proposed returning rejected changes to the agent. The submit step already does that.
- It proposed dropping per-check resets that are a correctness boundary in the RFC.
- It read workflow-start span errors as failed image builds.
- It said a 90–129 s pause expires a 5-minute prompt cache.

Each was refuted by a file, an event, or a query, and the report says which.

## 5. Report

It followed the SKILL.md template: speed top 3 (VM deletion ≈ 50 s/session, S; dependency cache ≈ 50 s/iteration, M; parallel type check and lint ≈ 20 s/coding run, M), tokens top 3 (planning on a cheaper model ≈ 13% of spend, S; resume planning with the answer instead of a cold re-run ≈ 6%, M; stop runs that can no longer succeed ≈ 5%, S–M), then the disagreements and the gaps (no app-start, sign-in, or web DB spans).

## Lessons for the next audit

- Order by SUM first. p95 alone pointed at the slow web pages; SUM showed the time was in step-run overheads.
- Ledger tables need the event log to explain repeats. A repeat run's cause is often a person, not a bug.
- Phase times from the app's own records were more precise than spans: they split checks out of the agent's time, which the spans nest.
- The Honeycomb MCP prints a time-series chart per calculation and group. Keep to three or four calculations and a coarse granularity, or the replies cost more than the data.
