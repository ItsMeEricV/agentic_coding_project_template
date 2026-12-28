"""Query the read-only telemetry export. See docs/telemetry.md."""

import sqlite3
import sys
from pathlib import Path

EXPORT = Path(__file__).resolve().parent.parent / "telemetry.db"
MAX_ROWS = 200


def percentile(q):
    class Percentile:
        def __init__(self):
            self.values = []

        def step(self, value):
            if value is not None:
                self.values.append(value)

        def finalize(self):
            if not self.values:
                return None
            return sorted(self.values)[round(q * (len(self.values) - 1))]

    return Percentile


def main(argv):
    if argv[:1] == ["tables"]:
        query = "select name, sql from sqlite_master where type = 'table'"
    elif len(argv) == 2 and argv[0] == "sql":
        query = argv[1]
    else:
        sys.exit('usage: telemetry.py tables | telemetry.py sql "select ..."')
    db = sqlite3.connect(f"file:{EXPORT}?mode=ro&immutable=1", uri=True)
    db.create_aggregate("p50", 1, percentile(0.50))
    db.create_aggregate("p95", 1, percentile(0.95))
    try:
        cursor = db.execute(query)
    except sqlite3.Error as error:
        sys.exit(f"query failed: {error}")
    print("\t".join(column[0] for column in cursor.description or []))
    rows = cursor.fetchmany(MAX_ROWS + 1)
    for row in rows[:MAX_ROWS]:
        print("\t".join(str(value) for value in row))
    if len(rows) > MAX_ROWS:
        print(f"... more than {MAX_ROWS} rows; aggregate or add a limit")


main(sys.argv[1:])
