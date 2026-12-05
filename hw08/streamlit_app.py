"""Wildcat Capital Insights: entry point.

Run from the hw08/ folder:   python -m streamlit run streamlit_app.py

This file runs before every page. It
1. sets the page config,
2. loads the data once (cached with @st.cache_data),
3. draws the shared sidebar filters (stored in st.session_state with key=),
4. hands over to the selected page with st.navigation.
"""

import streamlit as st

from wildcat import data

st.set_page_config(
    page_title="Wildcat Capital Insights",
    page_icon=":material/insights:",
    layout="wide",
)


@st.cache_data(show_spinner="Loading Wildcat Capital data...")
def get_data():
    """Read the CSVs once and build the two app tables (cached across reruns and pages)."""
    tables = data.load_tables()
    return data.build_monthly(tables), data.client_snapshots(tables)


monthly, snapshots = get_data()
st.session_state["monthly"] = monthly
st.session_state["snapshots"] = snapshots

# ---------------------------------------------------------------------------
# Shared sidebar filters: the same on every page. key= stores each choice in
# st.session_state, so it stays put when the user switches pages.
# ---------------------------------------------------------------------------
years = sorted(monthly["year"].unique().tolist())
all_tiers = ["Retail", "HNW", "UHNW"]
all_regions = sorted(monthly["region"].unique().tolist())

st.sidebar.header("Filters")
st.sidebar.selectbox(
    "Year", years, index=len(years) - 1, key="year",
    help="One year at a time, so every growth measure has exactly one prior year.",
)
st.sidebar.multiselect("Client tier", all_tiers, default=all_tiers, key="tiers")
st.sidebar.multiselect("Region", all_regions, default=all_regions, key="regions")
st.sidebar.caption("Region = the advisor's region. Data: Wildcat Capital (synthetic).")

pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview",
            icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer",
            icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer",
            icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
]
st.navigation(pages).run()
