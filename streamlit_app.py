"""U.S. Labor Market Dashboard.

Run with:  streamlit run streamlit_app.py

Reads the CSV saved by collect_data.py. It never calls the BLS API itself.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_data(modified_time):
    """Load the CSV as a table with one row per month and one column per series.

    modified_time is not used inside the function. Passing it in makes
    Streamlit reload the data whenever the CSV changes.
    """
    df = pd.read_csv(DATA_DIR / "labor_data.csv", parse_dates=["date"])
    return df.pivot(index="date", columns="series_name", values="value")


st.set_page_config(page_title="U.S. Labor Market Dashboard", layout="wide")

data = load_data((DATA_DIR / "labor_data.csv").stat().st_mtime)
last_updated = (DATA_DIR / "last_updated.txt").read_text().strip()

st.title("U.S. Labor Market Dashboard")
st.caption(
    f"Data through {data.index.max():%B %Y}. Last updated {last_updated}. "
    "Source: U.S. Bureau of Labor Statistics, seasonally adjusted."
)

# --- Headline cards: latest value and change from the previous month ---------
payrolls = data["Total nonfarm employment"]  # in thousands
unemployment = data["Unemployment rate"]
u6 = data["U-6 underemployment rate"]
# fill_method=None stops pandas from filling in missing months
wage_growth = data["Average hourly earnings"].pct_change(12, fill_method=None) * 100

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Nonfarm employment",
    f"{payrolls.iloc[-1] / 1000:.1f}M",
    f"{payrolls.diff().iloc[-1] * 1000:+,.0f} jobs",
)
# delta_color="inverse" shows a rise in unemployment as red instead of green
col2.metric(
    "Unemployment rate",
    f"{unemployment.iloc[-1]:.1f}%",
    f"{unemployment.diff().iloc[-1]:+.1f} pts",
    delta_color="inverse",
)
col3.metric(
    "U-6 underemployment",
    f"{u6.iloc[-1]:.1f}%",
    f"{u6.diff().iloc[-1]:+.1f} pts",
    delta_color="inverse",
)
col4.metric(
    "Wage growth (year over year)",
    f"{wage_growth.iloc[-1]:.1f}%",
    f"{wage_growth.diff().iloc[-1]:+.1f} pts",
)

# --- Trend chart -------------------------------------------------------------
st.subheader("Trends")
series = st.selectbox("Choose a series", data.columns)
st.plotly_chart(
    px.line(data, y=series, labels={"date": "", series: series}),
    width="stretch",
)

# TODO: let the trend chart show several series, with a date-range slider
# TODO: jobs added bar chart, colored by sign
# TODO: rate comparison (U-3 vs. U-6, participation vs. employment-population)
# TODO: sector view, indexed to January 2020 = 100
# TODO: data table with a CSV download button
