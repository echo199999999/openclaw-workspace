#!/usr/bin/env python3
import argparse
import csv
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    args = ap.parse_args()

    groups = defaultdict(list)
    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["booklet"], r["index_name"], r["change_type"])
            groups[key].append(r)

    for key in sorted(groups):
        booklet, index_name, change_type = key
        rows = groups[key]
        print(f"\n[{booklet}] {index_name} - {change_type} ({len(rows)})")
        for r in rows:
            cn = r.get("chinese_name", "")
            code = r.get("exchange_code", "")
            suffix = f" | {cn} | {code}" if (cn or code) else ""
            print(f"- {r['english_name']}{suffix}")


if __name__ == "__main__":
    main()
