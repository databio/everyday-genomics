#!/usr/bin/env python3
"""NHGRI's DNA sequencing cost series (cost per megabase and per human genome).

NHGRI publishes the series as a spreadsheet linked from its cost data page.
The file name carries the date of the last data point, so the link is read
from the page on every run. NHGRI last added data in May 2022; if it resumes,
the new spreadsheet is picked up here without a change.

Rows are dated by the month of each NHGRI data point (not every month has
one)."""
import io
import re
from urllib.parse import urljoin

import pandas as pd

from common import _session, load_config, log, read_csv, write_csv

PAGE = "https://www.genome.gov/about-genomics/fact-sheets/DNA-Sequencing-Costs-Data"
TAG = "nhgri_sequencing_cost_table"


def fetch() -> pd.DataFrame:
    page = _session.get(PAGE, timeout=60)
    page.raise_for_status()
    links = re.findall(r'href="([^"]*Sequencing_Cost_Data_Table[^"]*\.xlsx?)"', page.text)
    if not links:
        raise RuntimeError(f"No cost data spreadsheet linked from {PAGE}")
    url = urljoin(PAGE, links[0])
    log.info("NHGRI spreadsheet: %s", url)
    xls = _session.get(url, timeout=120)
    xls.raise_for_status()
    df = pd.read_excel(io.BytesIO(xls.content), sheet_name=0)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Date"])
    df["date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m")
    return df


def main():
    cfg = load_config()
    df = fetch()
    for name, m in cfg["metrics"].items():
        if m["source"] != "nhgri_cost":
            continue
        rows = read_csv(name)
        for _, r in df.iterrows():
            rows[r["date"]] = {"date": r["date"], "value": round(float(r[m["column"]]), 6),
                               "source": TAG, "notes": rows.get(r["date"], {}).get("notes", "")}
        write_csv(name, rows)
    log.info("NHGRI cost: source runs through %s", df["date"].max())


if __name__ == "__main__":
    main()
