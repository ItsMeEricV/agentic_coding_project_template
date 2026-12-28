# Telemetry export

`python3 cli/telemetry.py tables` lists the tables. `python3 cli/telemetry.py sql "select ..."` runs one read-only query. The SQL is SQLite, with two added aggregates: `p50(x)` and `p95(x)`. Times are in milliseconds.

- `sentry_spans`: `week` (`last` or `this`), `op` (`http.server` for a request, `db` for a query), `route`, `description`, `duration_ms`. Every request is sampled.
- `job_spans`: `job_id`, `step_run_id`, `step`, `name`, `parent`, `start_ms`, `duration_ms`. The span `step_run` is the parent of the others.
- `job_events`: `job_id`, `at_ms`, `kind`, `step_run_id`. Kinds: `step_started`, `step_finished`, `question_asked`, `person_answered`.
- `model_calls`: one row per step run, with `model`, `calls`, `input_tokens` (cached tokens not included), `cache_read_tokens`, `output_tokens`, `cost_usd`. Cache writes are not recorded.

A higher `job_id` is a newer job. A job is `plan`, then `write`, then `review`. Each step run gets a new VM, and the next step starts when the VM of the one before it is gone.
