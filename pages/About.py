import streamlit as st

import style
from query import connect

# Edit this line to match where YOUR data came from.
SOURCE = ("Agmarknet daily mandi prices published by the Government of India. "
          "This copy comes from the Kaggle dataset 'India Mandi Daily Commodity Prices', "
          "filtered to Madhya Pradesh. It is a third-party copy, so a few figures may "
          "differ from the official site.")

st.set_page_config(page_title="About | Ask Mandi", layout="wide")
style.inject()


@st.cache_resource
def database():
    return connect()


def run(sql):
    return database().cursor().execute(sql).df()


style.hero("About the data", "Source, coverage and known limitations.")
st.write(SOURCE)
st.markdown("""
- Prices are in **₹ per quintal** (1 quintal = 100 kg).
- **Modal price** is the most common trading price of the day. The app shows the median of modal prices.
- Different markets, varieties and grades are combined, so a figure here can differ from one market's board.
- Missing days mean a market didn't report, not that the price was zero.
""")

stats = run("""SELECT count(*) rows, count(DISTINCT commodity) crops, count(DISTINCT district) districts,
               count(DISTINCT market) markets, CAST(min(arrival_date) AS DATE) first,
               CAST(max(arrival_date) AS DATE) last FROM prices""").iloc[0]
a, b, c, d = st.columns(4)
a.metric("Rows", f"{stats['rows']:,}")
b.metric("Crops", stats["crops"])
c.metric("Districts", stats["districts"])
d.metric("Markets", stats["markets"])
st.caption(f"Covers {stats['first']:%d %b %Y} to {stats['last']:%d %b %Y}")

st.subheader("Coverage by district")
st.dataframe(run("""SELECT district, count(DISTINCT market) AS markets,
                    count(DISTINCT commodity) AS crops,
                    count(DISTINCT CAST(arrival_date AS DATE)) AS days_with_data,
                    count(*) AS rows FROM prices GROUP BY 1 ORDER BY rows DESC"""),
             hide_index=True, width="stretch")
st.subheader("Most reported crops")
st.dataframe(run("""SELECT commodity AS crop, count(*) AS rows,
                    count(DISTINCT district) AS districts FROM prices
                    GROUP BY 1 ORDER BY rows DESC LIMIT 20"""), hide_index=True, width="stretch")