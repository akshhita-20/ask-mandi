import streamlit as st

CSS = """
<style>
.block-container {padding-top: 5rem; max-width: 1180px;}
h1, h2, h3 {letter-spacing: -0.01em; font-weight: 650;}
h3 {font-size: 1.25rem;}
.hero {border-bottom: 1px solid #E3E8E6; padding-bottom: 1rem; margin-bottom: 1.4rem;}
.hero .kicker {text-transform: uppercase; letter-spacing: .09em; font-size: .72rem;
               color: #1F5F4A; font-weight: 600; margin: 0; line-height: 1.5;}
.hero h1 {margin: .2rem 0 .3rem 0; padding: 0; font-size: 2.05rem;}
.hero p {margin: 0; color: #5B6770; font-size: .95rem;}
[data-testid="stMetric"] {background: #F6F8F7; border: 1px solid #E3E8E6;
                          border-radius: 8px; padding: 14px 16px;}
[data-testid="stMetricLabel"] {color: #5B6770;}
[data-testid="stSidebar"] {border-right: 1px solid #E3E8E6;}
button[data-baseweb="tab"] {font-weight: 500;}
.stButton > button, .stDownloadButton > button {border-radius: 6px;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 8px;}
#MainMenu, footer {visibility: hidden;}
</style>
"""

ACCENT = "#1F5F4A"


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle, kicker="Madhya Pradesh mandi prices"):
    st.markdown(
        f'<div class="hero"><p class="kicker">{kicker}</p><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )