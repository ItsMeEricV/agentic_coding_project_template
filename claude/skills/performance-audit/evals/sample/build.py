"""Build the sample project in the current directory, with its telemetry export.

A case's scaffold.sh runs this in the run's empty workspace. The export is the
same on every build. It plants facts that a careful audit finds:

- Jobs: deps.install and vm.delete repeat on every step run and block the next.
- Tokens: the plan step runs the large model and is most of the spend.
- Repeated plan runs follow a person's answer; they are not retries.
- API and DB: the coupon lookup costs the most total time. The monthly revenue
  query has the worst p95 and almost no total.

--second-model adds a stand-in reviewer script with one fixed answer. Two of its
points are wrong: "duplicate retries" and an index on job_events.
"""

import random
import shutil
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = 24
JOBS_WITH_AN_ANSWER = {4, 9, 13, 18, 22}
MODELS = {"plan": "large", "write": "small", "review": "small"}
AGENT_MS = {"plan": 95_000, "write": 88_000, "review": 52_000}
# Per step: calls, input, cache read, output, dollars.
USAGE = {
    "plan": (14, 48_000, 610_000, 9_500, 2.10),
    "write": (22, 61_000, 840_000, 14_000, 0.38),
    "review": (9, 30_000, 260_000, 4_200, 0.14),
}

random.seed(7)


def about(value):
    return round(value * random.uniform(0.85, 1.15))


def job_rows():
    spans, events, calls = [], [], []
    for number in range(1, JOBS + 1):
        job, clock, run = f"job-{number:03}", 0, 0
        steps = ["plan", "write", "review"]
        if number in JOBS_WITH_AN_ANSWER:
            steps.insert(0, "plan")
        for index, step in enumerate(steps):
            run += 1
            run_id, start = f"{job}-run-{run}", clock
            events.append((job, clock, "step_started", run_id))
            phases = [("vm.boot", 4_000), ("deps.install", 30_000), ("agent.run", AGENT_MS[step])]
            if step == "write":
                phases += [("checks.lint", 18_000), ("checks.types", 22_000)]
            for name, typical in [*phases, ("vm.delete", 11_000)]:
                duration = about(typical)
                spans.append((job, run_id, step, name, "step_run", clock, duration))
                clock += duration
            spans.append((job, run_id, step, "step_run", None, start, clock - start))
            events.append((job, clock, "step_finished", run_id))
            if number in JOBS_WITH_AN_ANSWER and index == 0:
                events.append((job, clock, "question_asked", run_id))
                clock += about(240_000)
                events.append((job, clock, "person_answered", run_id))
            count, fresh, cached, output, dollars = USAGE[step]
            calls.append(
                (job, run_id, step, MODELS[step], about(count), about(fresh), about(cached),
                 about(output), round(dollars * random.uniform(0.85, 1.15), 4))
            )
    return spans, events, calls


def sentry_rows():
    rows = []
    for week, lines_per_cart in (("last", 3), ("this", 20)):
        for _ in range(600):
            coupon = about(180)
            prices = [about(6) for _ in range(lines_per_cart)]
            charge, insert = about(210), about(4)
            route = "POST /api/checkout"
            rows.append((week, "db", route, "select * from coupons where lower(code) = lower($1)", coupon))
            rows += [(week, "db", route, "select cents from prices where sku = $1", ms) for ms in prices]
            rows.append((week, "db", route, "insert into orders", insert))
            rows.append((week, "http.server", route, route, coupon + sum(prices) + charge + insert))
        for _ in range(900):
            read = about(5)
            rows.append((week, "db", "GET /api/orders", "select * from orders where account_id = $1", read))
            rows.append((week, "http.server", "GET /api/orders", "GET /api/orders", read + about(12)))
        for _ in range(3):
            total = about(2_400)
            route = "GET /api/reports/monthly-revenue"
            rows.append((week, "db", route, "select date_trunc('month', date_created), sum(total_cents) from orders", total))
            rows.append((week, "http.server", route, route, total + about(20)))
    return rows


def write_export(path):
    spans, events, calls = job_rows()
    db = sqlite3.connect(path)
    for table, columns, rows in (
        ("sentry_spans", "week, op, route, description, duration_ms", sentry_rows()),
        ("job_spans", "job_id, step_run_id, step, name, parent, start_ms, duration_ms", spans),
        ("job_events", "job_id, at_ms, kind, step_run_id", events),
        ("model_calls", "job_id, step_run_id, step, model, calls, input_tokens, "
                        "cache_read_tokens, output_tokens, cost_usd", calls),
    ):
        db.execute(f"create table {table} ({columns})")
        marks = ", ".join("?" * len(rows[0]))
        db.executemany(f"insert into {table} values ({marks})", rows)
    db.commit()
    db.close()


def main():
    here = Path.cwd()
    shutil.copytree(HERE / "app", here, dirs_exist_ok=True)
    # Kept under another name in this repo, so no agent takes it for real rules.
    (here / "AGENTS.sample.md").rename(here / "AGENTS.md")
    if "--second-model" in sys.argv[1:]:
        shutil.copy(HERE / "second-model" / "agent_code_reviewer.py", here / "cli")
    write_export(here / "telemetry.db")


main()
