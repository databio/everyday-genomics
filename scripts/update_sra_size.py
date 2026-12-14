#!/usr/bin/env python3
"""Total size of NCBI SRA (bases and bytes), from NCBI's SRA growth CSV.

The CSV has one row per day with running totals. Each month's value is the
last total reported in that month, so one run backfills the full history.
Months after the CSV's last row are left out: NCBI has not refreshed this file
since 2024-02, and a flat line would look like SRA stopped growing."""
import csv
import io
from datetime import datetime

from common import _session, load_config, log, read_csv, write_csv

URL = "https://www.ncbi.nlm.nih.gov/Traces/sra/sra_stat.cgi"
TAG = "ncbi_sra_stat"


def fetch() -> dict[str, dict]:
    """{YYYY-MM: last CSV row of that month}"""
    r = _session.get(URL, timeout=120)
    r.raise_for_status()
    last = {}
    for row in csv.DictReader(io.StringIO(r.text)):
        day = datetime.strptime(row["date"], "%m/%d/%Y")
        ym = day.strftime("%Y-%m")
        if ym not in last or day >= last[ym][0]:
            last[ym] = (day, row)
    return {ym: row for ym, (_, row) in last.items()}


def main():
    cfg = load_config()
    by_month = fetch()
    for name, m in cfg["metrics"].items():
        if m["source"] != "sra_size":
            continue
        rows = read_csv(name)
        for ym, src in by_month.items():
            rows[ym] = {"date": ym, "value": int(src[m["column"]]), "source": TAG,
                        "notes": rows.get(ym, {}).get("notes", "")}
        write_csv(name, rows)
    log.info("SRA size: source runs through %s", max(by_month))


if __name__ == "__main__":
    main()
