# Data pack template

One Markdown file, under about 40k tokens. Tables only. Every table has an id and the query or call behind it. No user content (titles, prompts, transcripts, messages), no secrets, no personal data; use opaque ids.

```markdown
# Data pack: <project>, <sample>

## Sample

- What: <the 20 most recent sessions | production traffic> ; window <from> → <to> (UTC)
- Units: <ids, or how they were chosen>
- Sources: <Honeycomb env/datasets | ledger via <API or MCP server> | bills>
- Gaps: <phases with no span, fields the ledger lacks>

## Context (5–10 lines)

What a unit of work is, its phases in order, which model each step uses and why, and anything the numbers need to be read right (a vendor span that ends at headers, a subscription channel whose cost is notional).

## H1. <title> — query <id or link>

| ... | n | p50 ms | p95 ms | sum s |

## W1. <ledger table> — call <name(args)>

| unit | step | model | cost $ | input | cache read | cache write | output | calls |

## Rollups

Totals per area, so a reader knows what 100% is.
```

Keep raw rows out. When a table would be long, keep the top 10 to 20 by total and add one OTHER row.
