"""Download one year of Madhya Pradesh prices, one day per file. Safe to re-run."""
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from ingest import KEY, fetch

RAW = Path("data/raw")


def day_rows(day):
    rows = []
    while True:
        page = fetch(1000, len(rows), {"State": "Madhya Pradesh",
                                       "Arrival_Date": day.strftime("%d/%m/%Y")})
        if not page:
            return rows
        rows.extend(page)


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set DATA_GOV_API_KEY first.")
    RAW.mkdir(parents=True, exist_ok=True)
    for back in range(1, 366):
        day = date.today() - timedelta(days=back)
        path = RAW / f"{day}.csv"
        if path.exists():
            continue
        rows = day_rows(day)
        print(day, len(rows), "rows")
        if rows:  # empty days are retried on the next run
            pd.DataFrame(rows).to_csv(path, index=False)
        time.sleep(1)
