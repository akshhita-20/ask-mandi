"""Question -> SQL (Gemini) -> safety check -> DuckDB, with retries."""
from dotenv import load_dotenv

load_dotenv()

import os
import time
from datetime import timedelta

import duckdb
import requests

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
DATA = "data/mandi.parquet"
MAX_ROWS = 1000

# Hindi and short names -> English word found in the official crop names
ALIASES = {"gehu": "wheat", "gehun": "wheat", "chana": "gram", "pyaz": "onion", "pyaj": "onion",
           "aloo": "potato", "alu": "potato", "tamatar": "tomato", "soya": "soya",
           "soybean": "soya", "makka": "maize", "dhan": "paddy", "lahsun": "garlic",
           "sarson": "mustard", "kapas": "cotton", "mirchi": "chilli"}


def connect(path=DATA):
    con = duckdb.connect()
    con.execute(f"CREATE TABLE prices AS SELECT * FROM read_parquet('{path}')")
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")
    return con


def check(sql):
    sql = sql.strip().rstrip(";").strip()
    statements = duckdb.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT is allowed.")
    return sql


def ask_llm(prompt):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env or the Streamlit secrets.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    problem = "unknown"
    for attempt in range(4):
        try:
            r = requests.post(
                url,
                headers={"x-goog-api-key": key},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0}},
                timeout=60,
            )
        except requests.RequestException as error:
            problem = type(error).__name__
        else:
            if r.ok:
                try:
                    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                except (KeyError, IndexError, ValueError):
                    raise RuntimeError("The AI gave no answer. Try rewording the question.")
                return text.replace("```sql", "").replace("```", "").strip()
            if r.status_code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"AI service error (HTTP {r.status_code}). Check key and model.")
            problem = f"HTTP {r.status_code}"
        time.sleep(2 ** attempt)
    raise RuntimeError(f"The AI service is busy ({problem}). Try again in a minute.")


def build_prompt(con, question):
    latest = con.execute("SELECT CAST(max(arrival_date) AS DATE) FROM prices").fetchone()[0]
    crops = [r[0] for r in con.execute("SELECT DISTINCT commodity FROM prices ORDER BY 1").fetchall()]
    districts = [r[0] for r in con.execute("SELECT DISTINCT district FROM prices ORDER BY 1").fetchall()]
    month_start = latest.replace(day=1)
    prev_end = month_start - timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    hindi = ", ".join(f"{k}={v}" for k, v in ALIASES.items())
    return f"""Write one DuckDB SELECT query. Return only SQL.
Table prices(arrival_date TIMESTAMP, district, market, commodity, variety, grade,
min_price, max_price, modal_price). Prices are rupees per quintal.

Date rules. Always compare CAST(arrival_date AS DATE).
"today" or "latest" = {latest}
"yesterday" = {latest - timedelta(days=1)}
"last 7 days" or "last week" = {latest - timedelta(days=6)} to {latest}
"last 30 days" = {latest - timedelta(days=29)} to {latest}
"this month" = {month_start} to {latest}
"last month" = {prev_start} to {prev_end}
A month name without a year = its most recent occurrence up to {latest}.
A date such as 05/03 means day/month (5 March).

Names: use the exact spelling from these lists, matching the user's spelling to the closest one.
If the user names a crop family (for example "gram"), use commodity ILIKE '%gram%'.
Hindi names: {hindi}
Commodities: {crops}
Districts: {districts}

For a typical price use median(modal_price) and also return count(*) AS records.
For "top" or "highest" questions use ORDER BY and LIMIT.

Examples (names are only an illustration):
Q: median wheat price in Indore last month
SQL: SELECT median(modal_price) AS median_price, count(*) AS records FROM prices WHERE commodity = 'Wheat' AND district = 'Indore' AND CAST(arrival_date AS DATE) BETWEEN '{prev_start}' AND '{prev_end}'
Q: top 5 markets for onion
SQL: SELECT market, median(modal_price) AS median_price, count(*) AS records FROM prices WHERE commodity = 'Onion' GROUP BY market ORDER BY median_price DESC LIMIT 5

Question: {question}"""


def run_sql(con, sql):
    sql = check(sql)
    return sql, con.execute(f"SELECT * FROM ({sql}) LIMIT {MAX_ROWS}").df()


def answer(con, question):
    prompt = build_prompt(con, question)
    sql = ask_llm(prompt)
    first = None
    for attempt in range(2):
        try:
            sql, df = run_sql(con, sql)
        except Exception as error:
            if attempt == 1:
                if first:
                    return first
                raise
            problem = f"This SQL failed:\n{sql}\nError: {error}"
        else:
            if not df.empty or attempt == 1:
                return sql, df
            first = (sql, df)
            problem = f"This SQL returned no rows:\n{sql}\nCheck names against the lists and the date rules."
        sql = ask_llm(f"{prompt}\n{problem}\nWrite a corrected query. Return only SQL.")
