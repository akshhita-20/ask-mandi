"""Combine the daily files into one clean Parquet file."""
from pathlib import Path

import pandas as pd

TEXT = ["district", "market", "commodity", "variety", "grade"]
PRICES = ["min_price", "max_price", "modal_price"]


def clean(df):
    df = df.rename(columns=str.lower)
    for col in TEXT:
        df[col] = df[col].astype("string").str.strip()
    for col in PRICES:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["arrival_date"] = pd.to_datetime(df["arrival_date"], format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["arrival_date", "modal_price"])
    df = df[df["modal_price"] > 0]
    return df[["arrival_date"] + TEXT + PRICES].drop_duplicates()


if __name__ == "__main__":
    files = sorted(Path("data/raw").glob("*.csv"))
    if not files:
        raise SystemExit("No files in data/raw. Run download.py first.")
    out = clean(pd.concat([pd.read_csv(f, dtype=str) for f in files]))
    out.to_parquet("data/mandi.parquet", index=False)
    print(len(out), "rows,", out.arrival_date.min().date(), "to", out.arrival_date.max().date())
