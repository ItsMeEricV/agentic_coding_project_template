---
name: performance-audit
description: Use when asked to find where an app is slow or where its money goes, and what to change first, from real telemetry and bills — a performance audit, a speed or latency review, slow pages or endpoints, slow database queries, start-up or job time, cloud or vendor cost, or LLM token spend ("why is this slow", "cut our token bill", "what should we optimize", "audit our infra cost", "top 3 speedups"). Not for fixing one known bug, writing instrumentation, profiling one page in a browser, or a code review of a diff.
---

# Performance Audit

An audit is only as good as its evidence. This skill turns "make it faster and cheaper" into a short, ranked list where every item names the row of data it rests on, the saving it buys, and what it costs to build. It covers five areas; do the ones the user asked for, or all five when they asked for an audit without naming one.

| Area                | Question                                                             | First source                                                     |
| ------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------- |
| App speed           | Where does wall time go, end to end?                                 | Traces: slowest root spans, then their children; start-up phases |
| Infrastructure cost | Which product on which bill costs the most, and what code drives it? | The vendors' billing pages or APIs, by product                   |
| DB speed            | Which queries cost the most total time?                              | DB spans in traces, or `pg_stat_statements`                      |
| API speed           | Which routes and outbound calls are slow at p50 and p95?             | Request spans by route; client spans by vendor                   |
| Token spend         | Which step and model cost the most, and how much is cached?          | The model-call ledger; gen_ai spans                              |

## 1. Pick the tools from the project

Read the **What to Watch → Observability sources** line in the project's `AGENTS.md`; when the project declares none, the user-level default in `~/.claude/CLAUDE.md` applies. It names the tools you may use (Honeycomb, Sentry, Axiom, Datadog, a model-call ledger, an app's own MCP or admin API) and the environments and datasets they hold. Use only declared sources, and check each one answers before you rely on it. When a source the audit needs is not declared, say so in the report rather than guessing a dashboard.

Bills are the exception, because projects rarely declare them and a cost audit starts there. When the user asked about cost and no bill is declared, ask them once for the last full month's invoice, by product, or for read access to billing. What they give you counts as declared. Do not rank or estimate dollars without it; if they have none, report infrastructure cost as a gap.

Then read the project's own data rules: which environments you may read, whether production databases or transcripts are off limits, which commands cost money. A performance audit is read-only. Never connect to a production database, read user content, or run a paid job unless the project says you may.

`references/sources.md` has a recipe per tool (Honeycomb, Sentry, Axiom, pg_stat_statements, a model ledger, vendor bills).

## 2. Fix the sample, then gather

Pick a sample the user will recognize: "the 20 most recent sessions", "the last 7 days of production", "this week's bill". Write down its ids and window; every later query uses the same window so the numbers add up.

For each area the audit covers, gather what `references/areas.md` lists, roughly in this order:

1. **Totals first.** Sum the wall time, the cost, or the tokens per unit of work, so you know what 100% is. A 10 s saving means nothing until you know it is 10 s of 120 s.
2. **Rank by total, then look at the tail.** Sort by `SUM(duration)` or `SUM(cost)` before p95: a 50 ms query run 10,000 times outranks a 2 s one run twice. Then read p50 and p95 for the top rows, because p95 is what a user waits for.
3. **Open a few examples.** One or two real traces or records of the top rows show what the aggregate hides (a phase that waits on another, a retry loop).
4. **Read the code behind each top row.** A span name is not a cause. Find the function, the query, or the config that produces it, and note the `file:line`.
5. **Explain repeats before calling them waste.** A unit that ran twice may be a retry, a person's answer, or a deliberate rerun. Read its event log or status history, not only the ledger, before you recommend removing it.
6. **Name the gaps.** A phase with no span, a field the ledger does not record (cache writes, for example), a route with no child spans: say it, because the second model will otherwise invent numbers for it.

Spend tokens carefully: prefer aggregate queries with few calculations over raw rows, and delegate mechanical per-record reads (one call per session or job) to a cheap subagent that writes a table to a file.

## 3. Build the data pack

One Markdown file, under about 40k tokens, at a scratch path. Tables only, no raw dumps, no user content, no secrets. `references/data-pack.md` has the template. Every table carries an id (`H1`, `W2`, …) and the query or call that produced it, so a recommendation can cite its row and anyone can rerun it.

## 4. Ask a second model

Use the `agent-code-reviewer` skill's script with the data pack and the project's design doc for the area (an architecture or tracing RFC) as `--file`s. Omit `--model`: the roster's default is the project's choice. Read the script's `--help` fresh; do not rely on a summary of its flags.

```bash
uv run cli/agent_code_reviewer.py --session <new uuid> \
  --file <data pack> --file <design doc> \
  "From this data, recommend the top 3 changes for <area 1> and the top 3 for <area 2>. Each names the evidence row it rests on (table id and row), an estimated saving in the table's units, and the effort (S/M/L)."
```

Without `--session`, the question joins any other unscoped one asked of that model in the last 30 minutes. Relay the token count the script prints on stderr (`--> <model>: tokens …`) in the report. The second model sees only the pack and the attached doc, so its answers are hypotheses.

If the script is missing, or stops for want of a key or a sign-in, finish without a second model: do not work through the rest of the roster or set up credentials. Rank from your own reading of the data, and say in the report that no second model was asked and why.

## 5. Check every answer

For each recommendation, look up the row it cites and the code it would change. Mark it **agree** or **disagree**, with the query, table row, or `file:line` that decides it. Disagree when:

- the row does not say what the claim needs (a vendor span that ends at the first byte, read as the full call);
- the saving double-counts time that runs in parallel, or counts a phase twice;
- the change is already built, or the code shows the cost is elsewhere;
- it optimizes something small (a total under a few percent of the area's total).

Then add any top item it missed. Your own reading of the data counts as much as the second model's; the point of asking it is a different prior, not a verdict.

## 6. Report

Result first, under about 800 words, saved at a scratch path and sent to whoever asked. The message you send gives the evidence, saving, and effort of every item itself; do not leave the evidence in the saved file.

```markdown
# Performance audit: <project>, <sample>

## Speed: top 3

1. **<change>** — evidence: <table/row or query>; saving: <number + unit, per what>; effort: <S/M/L>.
   ...

## Tokens: top 3

...

## Second model's points I disagreed with

- <claim> — <why, with the row, query, or file:line> (or: none asked, and why)

## Gaps

- <what the data could not show, and the instrumentation that would>
```

Estimate savings in the unit the user feels: seconds per session, dollars per month, tokens per step. Show the arithmetic in one clause ("11 s × 5 step-runs").

## Worked example

`references/worked-example.md` is a full run on a multi-service agent platform (Honeycomb traces and a model-call ledger read through the app's MCP): the queries, the data pack's shape, what the second model got right and wrong, and the final report.
