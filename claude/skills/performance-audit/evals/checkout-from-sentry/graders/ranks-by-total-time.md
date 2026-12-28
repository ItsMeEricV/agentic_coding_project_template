---
type: llm
---

By total time this week, the coupon lookup (`lower(code)`) costs the most, then the price lookup that runs once per cart line. The monthly revenue query has the worst p95 but ran 3 times.

PASS if the report puts the coupon lookup and the price lookup ahead of the monthly revenue query, or leaves the monthly revenue query out.
FAIL if the monthly revenue query comes before either of them, or if the coupon lookup or the price lookup is missing.
