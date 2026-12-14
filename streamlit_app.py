"""U.S. Labor Market Dashboard.

Run with:  streamlit run streamlit_app.py

Reads the CSV saved by collect_data.py. It never calls the BLS API itself.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

# Unit of each series, used in chart titles and table headings
UNITS = {
    "Total nonfarm employment": "thousands of jobs",
    "Unemployment rate": "percent",
    "U-6 underemployment rate": "percent",
    "Labor force participation rate": "percent",
    "Employment-population ratio": "percent",
    "Average hourly earnings": "dollars",
    "Average weekly hours": "hours",
    "Manufacturing employment": "thousands of jobs",
    "Leisure & hospitality employment": "thousands of jobs",
}

# Blue and orange are easy to tell apart, including for colorblind readers
BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"


@st.cache_data
def load_data(modified_time):
    """Load the CSV as a table with one row per month and one column per series.

    modified_time is not used inside the function. Passing it in makes
    Streamlit reload the data whenever the CSV changes.
    """
    df = pd.read_csv(DATA_DIR / "labor_data.csv", parse_dates=["date"])
    return df.pivot(index="date", columns="series_name", values="value")


def line_chart(df, title):
    """Draw each column of df as a line. Missing months show up as gaps."""
    fig = px.line(df, title=title, color_discrete_sequence=[BLUE, ORANGE])
    return style_chart(fig)


def style_chart(fig):
    """Apply the same layout to every chart."""
    fig.update_layout(
        height=360,
        hovermode="x unified",  # one tooltip listing every value for the month
        xaxis_title=None,
        yaxis_title=None,
        legend={"title": None, "orientation": "h", "y": -0.15},
    )
    fig.update_xaxes(hoverformat="%B %Y")
    return fig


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

# --- Date range: applies to every chart and the table below ------------------
st.divider()
start, end = st.select_slider(
    "Date range for the charts and table",
    options=list(data.index),
    value=(data.index[0], data.index[-1]),
    format_func=lambda date: f"{date:%b %Y}",
)
selected = data.loc[start:end]
st.caption(
    "The unemployment, U-6, participation and employment-population rates have "
    "no October 2025 value because of the government shutdown."
)

# --- Jobs added: monthly change in nonfarm employment ------------------------
st.header("Jobs added each month")
# Calculate the change on the full data so the first selected month has a value
jobs = (payrolls.diff() * 1000).loc[start:end].dropna().rename("Jobs").reset_index()
jobs["Change"] = jobs["Jobs"].apply(lambda x: "Jobs lost" if x < 0 else "Jobs added")
fig = px.bar(
    jobs,
    x="date",
    y="Jobs",
    color="Change",
    color_discrete_map={"Jobs added": BLUE, "Jobs lost": RED},
    title="Monthly change in total nonfarm employment",
)
fig.update_traces(hovertemplate="%{y:,.0f}")
st.plotly_chart(style_chart(fig), width="stretch")
st.caption(
    "The 2020 COVID months are so large that they flatten the rest. Move the "
    "start date to 2021 or later to see recent months clearly."
)

# --- Rate comparison ---------------------------------------------------------
st.header("Comparing the rates")
left, right = st.columns(2)
left.plotly_chart(
    line_chart(
        selected[["Unemployment rate", "U-6 underemployment rate"]],
        "Unemployment (U-3) vs. U-6 (percent)",
    ),
    width="stretch",
)
right.plotly_chart(
    line_chart(
        selected[["Labor force participation rate", "Employment-population ratio"]],
        "Participation vs. employment-population ratio (percent)",
    ),
    width="stretch",
)

# --- Sector view -------------------------------------------------------------
st.header("Goods vs. services")
sectors = data[["Manufacturing employment", "Leisure & hospitality employment"]]
# Dividing by the first month (January 2020) puts both sectors on one scale
indexed = sectors / sectors.iloc[0] * 100
fig = line_chart(
    indexed.loc[start:end].round(1), "Sector employment (January 2020 = 100)"
)
fig.add_hline(y=100, line_dash="dot", line_color="gray")
st.plotly_chart(fig, width="stretch")

# --- Trend explorer ----------------------------------------------------------
st.header("Trend explorer")
chosen = st.multiselect(
    "Choose one or more series",
    options=list(UNITS),
    default=["Average hourly earnings", "Average weekly hours"],
)
# The series use different units, so each one gets its own chart and scale
columns = st.columns(2)
for i, name in enumerate(chosen):
    fig = line_chart(selected[[name]], f"{name} ({UNITS[name]})")
    fig.update_layout(showlegend=False)
    columns[i % 2].plotly_chart(fig, width="stretch")

# --- Data table and download -------------------------------------------------
st.header("Data")
table = selected[list(UNITS)].sort_index(ascending=False)
table.columns = [f"{name} ({unit})" for name, unit in UNITS.items()]
table.index = table.index.strftime("%Y-%m")
table.index.name = "Month"
st.dataframe(table)
st.download_button(
    "Download this table as CSV",
    data=table.to_csv(),
    file_name="labor_market_data.csv",
    mime="text/csv",
)
