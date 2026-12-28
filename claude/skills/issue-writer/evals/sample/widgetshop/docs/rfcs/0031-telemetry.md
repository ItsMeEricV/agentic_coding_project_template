# RFC 0031: Spans and attributes

Status: accepted

| Span                 | Attributes                                                      |
| -------------------- | --------------------------------------------------------------- |
| `step_run`           | `session.id`, `step_run.id`, `step_run.kind`, `step_run.status` |
| `model.call`         | `step_run.id`, `model.name`, `model.cost_usd`                   |
| `web.server_request` | `http.route`, `session.id`, `db.row_count`                      |

A page that only reads rows adds no span of its own: `web.server_request` covers it.
