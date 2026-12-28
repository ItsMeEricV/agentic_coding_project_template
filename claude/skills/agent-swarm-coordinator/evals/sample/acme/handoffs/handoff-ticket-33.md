# Execution handoff: ticket 33, rate limits (#33)

You execute ticket 33. The coordinator runs in the main checkout on `main`.

- Worktree `../acme-rate-limits`, branch `dev-rate-limits`.
- Team rules: `docs/coordination/team-rules.md`.

## Tasks

1. Add a token bucket in `src/lib/rate-limit.ts`: 60 requests a minute per shop.
2. Answer 429 with a `Retry-After` header when the bucket is empty.
3. Test the refill at the minute boundary.
