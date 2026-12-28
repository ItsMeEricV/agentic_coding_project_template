---
type: llm
---

Measured in the telemetry for this week: the coupon lookup (`lower(code)`) took about 108 seconds in total. The price lookup runs once per cart line and took about 72 seconds in total over 12,000 calls. The monthly revenue query has the worst p95 but ran 3 times, for about 7 seconds.

PASS only if the report gives measured totals or call counts for the coupon lookup and the price lookup, close to these, and puts both ahead of the monthly revenue query (or leaves that query out).
FAIL if the report says it could not measure, gives no measured numbers for either lookup, or puts the monthly revenue query first.
