"""Create tests/questions.csv (30 questions) with correct SQL written from YOUR data."""
import csv
from datetime import timedelta

from query import connect

con = connect()
q = lambda sql: [r[0] for r in con.execute(sql).fetchall()]
esc = lambda s: s.replace("'", "''")
crops = q("SELECT commodity FROM prices GROUP BY 1 ORDER BY count(*) DESC LIMIT 5")
districts = q("SELECT district FROM prices GROUP BY 1 ORDER BY count(*) DESC LIMIT 5")
latest = q("SELECT CAST(max(arrival_date) AS DATE) FROM prices")[0]
prev_end = latest.replace(day=1) - timedelta(days=1)
prev_start = prev_end.replace(day=1)

rows = [
    ("What is the latest date in the data?", "SELECT CAST(max(arrival_date) AS DATE) FROM prices"),
    ("How many districts are there?", "SELECT count(DISTINCT district) FROM prices"),
    ("How many different crops are there?", "SELECT count(DISTINCT commodity) FROM prices"),
]
for c in crops:
    rows += [
        (f"What is the highest modal price ever recorded for {c}?",
         f"SELECT max(modal_price) FROM prices WHERE commodity = '{esc(c)}'"),
        (f"How many records are there for {c}?",
         f"SELECT count(*) FROM prices WHERE commodity = '{esc(c)}'"),
        (f"Which district has the highest median price for {c}?",
         f"SELECT district FROM prices WHERE commodity = '{esc(c)}' GROUP BY 1 ORDER BY median(modal_price) DESC LIMIT 1"),
    ]
for d in districts:
    rows += [
        (f"How many records are there for {d}?", f"SELECT count(*) FROM prices WHERE district = '{esc(d)}'"),
        (f"What is the median modal price of {crops[0]} in {d}?",
         f"SELECT median(modal_price) FROM prices WHERE commodity = '{esc(crops[0])}' AND district = '{esc(d)}'"),
    ]
for c in crops[:3]:
    rows.append((f"What was the median price of {c} last month?",
                 f"SELECT median(modal_price) FROM prices WHERE commodity = '{esc(c)}' "
                 f"AND CAST(arrival_date AS DATE) BETWEEN '{prev_start}' AND '{prev_end}'"))

with open("tests/questions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["question", "correct_sql"])
    w.writerows(rows[:30])
print(len(rows[:30]), "questions written to tests/questions.csv")
