import difflib
import re
from datetime import timedelta

import pandas as pd
import streamlit as st

from dates import pick_dates
import style
from query import ALIASES, answer, connect

st.set_page_config(page_title="Ask Mandi", layout="wide")
style.inject()

COMMON = set("""price prices rate rates what which show median average mean market markets mandi district
crop crops last month week year today yesterday highest lowest most paid top days date record records
from with between than every each compare trend does have many much cost sell best for the was were""".split())


@st.cache_resource
def database():
    return connect()


def run(sql, params=None):
    return database().cursor().execute(sql, params or []).df()


@st.cache_data(show_spinner=False, ttl=3600)
def cached_answer(question):
    """Cached, so clicking other widgets doesn't call the AI again."""
    return answer(database().cursor(), question)


@st.cache_data(show_spinner=False)
def known_names():
    return run("SELECT commodity FROM prices UNION SELECT district FROM prices").iloc[:, 0].tolist()


def suggest(question, names):
    known = {}
    for name in names:
        for w in re.findall(r"[A-Za-z]{3,}", name):
            known.setdefault(w.lower(), w)
    for word in re.findall(r"[A-Za-z]{3,}", question):
        low = word.lower()
        if low in COMMON:
            continue
        if low in ALIASES:
            options = [n for n in names if ALIASES[low] in n.lower()][:3]
        elif low in known or len(low) < 4:
            continue
        else:
            options = [known[m] for m in difflib.get_close_matches(low, list(known), n=3, cutoff=0.7)]
        for right in options:
            if right.lower() != low:
                yield word, right


def fix(word, right):
    st.session_state.question = re.sub(rf"\b{word}\b", right, st.session_state.question,
                                       flags=re.IGNORECASE)


def set_question(text):
    st.session_state.question = text


with st.sidebar:
    st.header("Filters")
    crops = run("""SELECT commodity FROM prices GROUP BY 1
                   ORDER BY count(*) DESC, commodity""")["commodity"].tolist()
    crop = st.selectbox("Crop (type to search)", crops, key="crop")
    places = run("SELECT DISTINCT district FROM prices WHERE commodity = ? ORDER BY 1", [crop])
    district = st.selectbox("District (type to search)",
                            ["All districts"] + places["district"].tolist(), key="district")
    first, latest = run("""SELECT CAST(min(arrival_date) AS DATE) a,
                           CAST(max(arrival_date) AS DATE) b FROM prices""").iloc[0]
    first, latest = pd.Timestamp(first).date(), pd.Timestamp(latest).date()
    period = pick_dates(first, latest)
    st.caption(f"Showing {period[0]:%d %b %Y} to {period[1]:%d %b %Y}")
    st.caption(f"Data available: {first:%d %b %Y} to {latest:%d %b %Y}. See **About** for the source.")

style.hero("Ask Mandi", f"Wholesale crop prices in rupees per quintal (100 kg). Data through {latest:%d %b %Y}.")

where, params = "commodity = ?", [crop]
if district != "All districts":
    where += " AND district = ?"
    params.append(district)
where += " AND CAST(arrival_date AS DATE) BETWEEN ? AND ?"
params += list(period)

st.subheader(f"{crop} · {district}")
overview, compare, season, ask = st.tabs(
    ["Trend", "Markets", "Best month", "Ask a question"])

with overview:
    trend = run(f"""SELECT CAST(arrival_date AS DATE) AS date, median(modal_price) AS price
                    FROM prices WHERE {where} GROUP BY 1 ORDER BY 1""", params)
    if trend.empty:
        st.warning("No records for this selection. Try another period or district.")
    else:
        trend["date"] = pd.to_datetime(trend["date"])
        end = trend["date"].max()
        recent = trend[trend["date"] > end - timedelta(days=7)]["price"].median()
        before = trend[(trend["date"] <= end - timedelta(days=7))
                       & (trend["date"] > end - timedelta(days=14))]["price"].median()
        change = None if pd.isna(before) else f"{(recent - before) / before * 100:+.1f}% vs previous 7 days"
        a, b, c, d = st.columns(4)
        a.metric("Typical price, last 7 days", f"₹{recent:,.0f}", change)
        b.metric("Lowest daily", f"₹{trend['price'].min():,.0f}")
        c.metric("Highest daily", f"₹{trend['price'].max():,.0f}")
        d.metric("Days with data", len(trend))
        st.line_chart(trend, x="date", y="price", y_label="₹ per quintal", color=style.ACCENT)
        st.caption(f"Latest record in this view: {end:%d %b %Y}")

with compare:
    markets = run(f"""WITH f AS (SELECT * FROM prices WHERE {where})
        SELECT market, district, median(modal_price) AS price, count(*) AS records
        FROM f WHERE arrival_date >= (SELECT max(arrival_date) FROM f) - INTERVAL 30 DAY
        GROUP BY 1, 2 ORDER BY price DESC""", params)
    if markets.empty:
        st.warning("No records for this selection.")
    else:
        top = markets.iloc[0]
        with st.container(border=True):
            st.markdown(f"**Highest recent price:** {top['market']} ({top['district']}), "
                        f"typically ₹{top['price']:,.0f} per quintal.")
        st.caption("Median price over the last 30 days of this view. Markets with few records are less reliable.")
        st.bar_chart(markets.head(10), x="market", y="price", horizontal=True, sort="-price", color=style.ACCENT)
        st.dataframe(markets, hide_index=True, width="stretch")
        st.download_button("Download CSV", markets.to_csv(index=False), "markets.csv")

with season:
    months = run(f"""SELECT month(arrival_date) AS n, strftime(min(arrival_date), '%b') AS month,
                     median(modal_price) AS price, count(DISTINCT arrival_date) AS days
                     FROM prices WHERE {where} GROUP BY 1 ORDER BY 1""", params)
    if months.empty:
        st.warning("No records for this selection.")
    else:
        best = months.loc[months["price"].idxmax()]
        st.write(f"Highest typical price: **{best['month']}**, ₹{best['price']:,.0f} "
                 f"({best['days']:.0f} days of data)")
        st.bar_chart(months, x="month", y="price", sort=False, color=style.ACCENT)
        st.caption("Past prices in the selected period. This is not a forecast.")

with ask:
    st.caption("Say the crop, place and time, e.g. “median wheat price in Indore last month”. "
               "The sidebar filters don't apply here.")
    examples = ["Which 5 markets paid the most for wheat?",
                "Median soybean price by month in Indore",
                "Which crop has the most records?"]
    for column, example in zip(st.columns(3), examples):
        column.button(example, width="stretch", on_click=set_question, args=(example,))
    question = st.text_input("Your question", key="question").strip()
    if question:
        for word, right in suggest(question, known_names()):
            st.button(f"Did you mean “{right}” instead of “{word}”?",
                      key=f"fix_{word}_{right}", on_click=fix, args=(word, right))
        try:
            with st.spinner("Working on it..."):
                sql, df = cached_answer(question)
        except Exception as error:
            st.error(f"{type(error).__name__}: {str(error)[:300]}")
        else:
            history = st.session_state.setdefault("history", [])
            if question not in history:
                history.insert(0, question)
                del history[5:]
            if df.empty:
                st.info("No matching data. Check the spelling and dates, or try a wider period.")
            else:
                st.dataframe(df, hide_index=True, width="stretch")
                numeric = df.select_dtypes("number").columns.tolist()
                first_col = df.columns[0]
                if len(df) > 1 and numeric and first_col not in numeric:
                    try:
                        draw = st.line_chart if pd.api.types.is_datetime64_any_dtype(df[first_col]) else st.bar_chart
                        draw(df.head(30), x=first_col, y=numeric[0], color=style.ACCENT)
                    except Exception:
                        pass
                if len(df) >= 1000:
                    st.caption("Showing the first 1,000 rows.")
                st.download_button("Download CSV", df.to_csv(index=False), "answer.csv")
            with st.expander("SQL used"):
                st.code(sql, language="sql")
    recent_questions = st.session_state.get("history", [])
    if recent_questions:
        st.caption("Recent questions")
        for text in recent_questions:
            st.button(text, key=f"hist_{text}", on_click=set_question, args=(text,))