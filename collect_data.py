"""Collect labor market data from the BLS Public Data API.

Run with:  python collect_data.py

The script requests every series in SERIES, cleans the response, merges it
into data/labor_data.csv, and only rewrites the file if something changed.

If the BLS_API_KEY environment variable is set, the registered v2 API is used.
Without a key it falls back to the public v1 API, so anyone can run it.
"""

import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

START_YEAR = 2020

# Paths are built from this file's location so the script runs on any computer
DATA_DIR = Path(__file__).parent / "data"
DATA_FILE = DATA_DIR / "labor_data.csv"
UPDATED_FILE = DATA_DIR / "last_updated.txt"

# BLS series ID -> readable name. All series are seasonally adjusted.
SERIES = {
    "CES0000000001": "Total nonfarm employment",  # thousands of jobs
    "LNS14000000": "Unemployment rate",  # percent
    "LNS11300000": "Labor force participation rate",  # percent
    "LNS12300000": "Employment-population ratio",  # percent
    "LNS13327709": "U-6 underemployment rate",  # percent
    "CES0500000003": "Average hourly earnings",  # dollars, total private
    "CES0500000002": "Average weekly hours",  # hours, total private
    "CES3000000001": "Manufacturing employment",  # thousands of jobs
    "CES7000000001": "Leisure & hospitality employment",  # thousands of jobs
}


def fetch_series(start_year, end_year):
    """Request all series from BLS and return the raw list of series."""
    payload = {
        "seriesid": list(SERIES),
        "startyear": str(start_year),
        "endyear": str(end_year),
    }
    version = "v1"
    api_key = os.environ.get("BLS_API_KEY")
    if api_key:
        version = "v2"
        payload["registrationkey"] = api_key

    url = f"https://api.bls.gov/publicAPI/{version}/timeseries/data/"
    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
    result = response.json()

    # BLS can return HTTP 200 even when the request failed, so check the status
    if result["status"] != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS request failed: {result['message']}")
    return result["Results"]["series"]


def clean_series(raw_series):
    """Turn the raw BLS response into a tidy table, one row per series-month."""
    rows = []
    for series in raw_series:
        if not series["data"]:
            raise RuntimeError(f"BLS returned no data for {series['seriesID']}")
        for item in series["data"]:
            rows.append(
                {
                    "series_id": series["seriesID"],
                    "series_name": SERIES[series["seriesID"]],
                    "year": item["year"],
                    "period": item["period"],
                    "value": item["value"],
                }
            )
    df = pd.DataFrame(rows)

    # M01-M12 are months; M13 is an annual average, which we don't want
    df = df[df["period"].between("M01", "M12")].copy()
    df["date"] = pd.to_datetime(df["year"] + "-" + df["period"].str[1:] + "-01")

    # BLS uses "-" for months it could not collect (October 2025 household
    # survey, because of the government shutdown). These become missing values.
    df["value"] = pd.to_numeric(df["value"].replace("-", None))

    return df[["series_id", "series_name", "date", "value"]]


def merge_data(stored, new):
    """Add new rows to the stored data, keeping the newest value for each month."""
    combined = pd.concat([stored, new])
    combined = combined.drop_duplicates(subset=["series_id", "date"], keep="last")
    return combined.sort_values(["series_id", "date"]).reset_index(drop=True)


def main():
    # Request the full range, not just the newest month: BLS revises earlier
    # months, and one request covers every year anyway.
    raw = fetch_series(START_YEAR, datetime.now().year)
    new = clean_series(raw)

    if DATA_FILE.exists():
        stored = pd.read_csv(DATA_FILE, parse_dates=["date"])
        updated = merge_data(stored, new)
        if updated.equals(stored):
            print("No new data. Nothing was changed.")
            return
    else:
        updated = merge_data(new.iloc[0:0], new)

    DATA_DIR.mkdir(exist_ok=True)
    updated.to_csv(DATA_FILE, index=False)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    UPDATED_FILE.write_text(timestamp + "\n")
    print(f"Saved {len(updated)} rows through {updated['date'].max():%B %Y}.")


if __name__ == "__main__":
    main()
