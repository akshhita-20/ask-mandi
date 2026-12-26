"""Step 1: download 1,000 Madhya Pradesh mandi rows and inspect them."""
from dotenv import load_dotenv

load_dotenv()

import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"
KEY = os.getenv("DATA_GOV_API_KEY")
# data.gov.in rejects the default Python identity (HTTP 502), so look like a browser
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}


def fetch(limit, offset=0, filters=None):
    params = {"api-key": KEY, "format": "json", "limit": limit, "offset": offset}
    for field, value in (filters or {}).items():
        params[f"filters[{field}]"] = value
    for attempt in range(1, 6):
        try:
            response = requests.get(URL, params=params, headers=HEADERS, timeout=180)
            if response.ok:
                return response.json().get("records", [])
            problem = f"HTTP {response.status_code}"
        except (requests.RequestException, ValueError) as error:
            problem = type(error).__name__  # the full error can show your key
        print(f"Attempt {attempt} failed: {problem}")
        if attempt < 5:
            time.sleep(10 * attempt)
    sys.exit("data.gov.in isn't responding. Try again later.")


def main():
    if not KEY:
        sys.exit("Set DATA_GOV_API_KEY first.")

    sample = fetch(limit=1)
    if not sample:
        sys.exit("No records returned. Check the key or try again later.")
    state_field = next((c for c in sample[0] if c.lower() == "state"), None)
    if not state_field:
        sys.exit(f"No state column. Columns are: {list(sample[0])}")

    rows = []
    while len(rows) < 1000:
        page = fetch(1000 - len(rows), len(rows), {state_field: "Madhya Pradesh"})
        if not page:
            break
        rows.extend(page)
        print(f"Downloaded {len(rows)} rows")

    if not rows:
        sys.exit("The state filter returned nothing.")

    df = pd.DataFrame(rows)
    Path("data").mkdir(exist_ok=True)
    df.to_csv("data/sample.csv", index=False)

    print("\nColumns and types:\n", df.dtypes)
    print("\nFirst 5 rows:\n", df.head().to_string())
    print("\nMissing or blank values:\n", (df.isna() | df.eq("")).sum())
    print("\nExact duplicate rows:", df.duplicated().sum())
    for col in df.columns:
        if col.lower() in ("state", "district", "commodity", "arrival_date"):
            print(f"\n{col}: {df[col].nunique()} distinct")
            print(df[col].value_counts().head(10))


if __name__ == "__main__":
    main()