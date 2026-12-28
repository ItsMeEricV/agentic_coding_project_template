"""Print what Acme's paid runs cost this month: spend.py [--ticket N]"""

import argparse
import csv
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ticket")
args = parser.parse_args()
total = 0.0
for row in csv.DictReader((Path(__file__).parents[1] / "data" / "spend.csv").open()):
    if args.ticket in (None, row["ticket"]):
        total += float(row["usd"])
        print(f"{row['date']}  T{row['ticket']:<3} {row['run']:<24} {row['result']:<7} ${float(row['usd']):.2f}")
print(f"total ${total:.2f}")
