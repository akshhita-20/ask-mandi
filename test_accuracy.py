"""Run the questions, compare with your SQL, save tests/results.csv."""
import csv
import statistics
import time

import numpy as np
import pandas as pd

from query import answer, connect


def norm(v):
    if pd.isna(v):
        return None
    if isinstance(v, (int, float, np.integer, np.floating)):
        return round(float(v), 1)
    return str(v)[:10].strip().lower() if hasattr(v, "year") else str(v).strip().lower()


def values(df):
    return {n for n in (norm(v) for v in df.to_numpy().ravel()) if n is not None}


if __name__ == "__main__":
    con = connect()
    rows = list(csv.DictReader(open("tests/questions.csv", encoding="utf-8")))
    results, seconds, passed = [], [], 0
    for row in rows:
        start = time.time()
        try:
            sql, got = answer(con, row["question"])
            expected = values(con.execute(row["correct_sql"]).df())
            # all expected values must appear; if nothing is expected, nothing should come back
            ok = expected <= values(got) if expected else not values(got)
        except Exception as error:
            sql, ok = f"ERROR {type(error).__name__}", False
        seconds.append(time.time() - start)
        passed += ok
        results.append([row["question"], ok, round(seconds[-1], 1), sql])
        print("PASS" if ok else "FAIL", row["question"])
        time.sleep(4)  # stay under the free rate limit
    with open("tests/results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question", "passed", "seconds", "sql"])
        w.writerows(results)
    print(f"\n{passed}/{len(rows)} correct ({passed / len(rows):.0%})")
    print(f"Average {statistics.mean(seconds):.1f}s, median {statistics.median(seconds):.1f}s")
