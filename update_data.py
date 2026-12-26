"""Add new days to data/mandi.parquet from the official data.gov.in API.

Safe to stop and re-run: each day is saved to data/raw first, and the
parquet file is rewritten at the end (or when the API stops responding).
"""
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from clean import clean
from download import day_rows

PARQUET = Path("data/mandi.parquet")
RAW = Path("data/raw")


def main():
    old = pd.read_parquet(PARQUET)
    last = old["arrival_date"].max().date()
    yesterday = date.today() - timedelta(days=1)
    print(f"Current data ends on {last}. Fetching {last + timedelta(days=1)} to {yesterday}.")
    RAW.mkdir(parents=True, exist_ok=True)

    day = last + timedelta(days=1)
    try:
        while day <= yesterday:
            path = RAW / f"{day}.csv"
            if not path.exists():
                rows = day_rows(day)
                print(day, len(rows), "rows")
                if rows:
                    pd.DataFrame(rows).to_csv(path, index=False)
                time.sleep(0.5)  # be gentle with the server
            day += timedelta(days=1)
    except SystemExit as stop:  # the API stopped responding: keep what we have
        print("Stopped early:", stop)

    files = [f for f in sorted(RAW.glob("*.csv")) if date.fromisoformat(f.stem) > last]
    if not files:
        print("No new days saved. Nothing to update.")
        return
    new = clean(pd.concat([pd.read_csv(f, dtype=str) for f in files]))
    merged = pd.concat([old, new]).drop_duplicates().sort_values("arrival_date")
    merged.to_parquet(PARQUET, index=False)
    print(f"Added {len(merged) - len(old):,} rows. Data now covers "
          f"{merged.arrival_date.min().date()} to {merged.arrival_date.max().date()}.")


if __name__ == "__main__":
    main()