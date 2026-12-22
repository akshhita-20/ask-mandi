from pathlib import Path
import pandas as pd

for path in Path("data").glob("*.csv"):
    print(path.name)
    print(pd.read_csv(path, nrows=5).to_string())