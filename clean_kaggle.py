from pathlib import Path

import pandas as pd

from clean import clean

parts = []
for path in Path("data").glob("*.csv"):
    if path.name == "sample.csv":
        continue
    print("Reading", path.name)
    for chunk in pd.read_csv(path, dtype=str, chunksize=200_000):
        parts.append(chunk[chunk["State"].str.strip() == "Madhya Pradesh"])

df = pd.concat(parts)
df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"], format="%Y-%m-%d").dt.strftime("%d/%m/%Y")
out = clean(df)
out.to_parquet("data/mandi.parquet", index=False)
print(len(out), "rows,", out.arrival_date.min().date(), "to", out.arrival_date.max().date())
print(out.district.nunique(), "districts")
