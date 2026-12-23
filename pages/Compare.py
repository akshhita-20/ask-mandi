import streamlit as st

from dates import pick_dates
import style
from query import connect

st.set_page_config(page_title="Compare | Ask Mandi", layout="wide")
style.inject()


@st.cache_resource
def database():
    return connect()


def run(sql, params=None):
    return database().cursor().execute(sql, params or []).df()


style.hero("Compare prices", "Put up to four districts or crops side by side over any period.")
mode = st.radio("Compare", ["Districts", "Crops"], horizontal=True)
crops = run("SELECT DISTINCT commodity FROM prices ORDER BY 1")["commodity"].tolist()
districts = run("SELECT DISTINCT district FROM prices ORDER BY 1")["district"].tolist()

if mode == "Districts":
    fixed = st.selectbox("Crop", crops)
    chosen = st.multiselect("Districts (type to search)", districts, max_selections=4)
    fixed_col, group_col = "commodity", "district"
else:
    fixed = st.selectbox("District", districts)
    chosen = st.multiselect("Crops (type to search)", crops, max_selections=4)
    fixed_col, group_col = "district", "commodity"

first, last = run("SELECT min(arrival_date) a, max(arrival_date) b FROM prices").iloc[0]
period = pick_dates(first.date(), last.date())

if not chosen:
    st.info("Pick at least one item.")
    st.stop()

marks = ", ".join("?" * len(chosen))
data = run(f"""SELECT CAST(arrival_date AS DATE) AS date, {group_col} AS name,
                      median(modal_price) AS price
               FROM prices
               WHERE {fixed_col} = ? AND {group_col} IN ({marks})
                 AND CAST(arrival_date AS DATE) BETWEEN ? AND ?
               GROUP BY 1, 2 ORDER BY 1""", [fixed, *chosen, *period])

if data.empty:
    st.warning("No records for this selection.")
    st.stop()

st.line_chart(data, x="date", y="price", color="name", y_label="₹ per quintal")

summary = data.groupby("name")["price"].agg(["median", "min", "max", "count"])
summary.columns = ["Typical (₹)", "Lowest (₹)", "Highest (₹)", "Days with data"]
st.dataframe(summary, width="stretch")
thin = summary.index[summary["Days with data"] < 0.5 * summary["Days with data"].max()].tolist()
if thin:
    st.warning("Far fewer days of data for: " + ", ".join(thin) + ". Treat this comparison with caution.")
st.download_button("Download CSV", data.to_csv(index=False), "comparison.csv")