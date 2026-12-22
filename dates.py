from datetime import timedelta

import streamlit as st

DAYS = {"All data": None, "Last 7 days": 7, "Last 30 days": 30, "Last 90 days": 90}


def pick_dates(first, last):
    choice = st.selectbox("Period", [*DAYS, "Single date", "Custom range"], key="period")
    if choice == "Single date":
        day = st.date_input("Date", last, first, last, format="DD/MM/YYYY", key="day")
        return day, day
    if choice == "Custom range":
        start = st.date_input("From", first, first, last, format="DD/MM/YYYY", key="start")
        end = st.date_input("To", last, first, last, format="DD/MM/YYYY", key="end")
        return min(start, end), max(start, end)
    days = DAYS[choice]
    return (max(first, last - timedelta(days=days - 1)) if days else first), last
