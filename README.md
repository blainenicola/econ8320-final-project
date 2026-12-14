# U.S. Labor Market Dashboard

Final project for ECON 8320, Tools for Data Analysis (Blaine Nicola).

A Streamlit dashboard of U.S. labor market data from the Bureau of Labor
Statistics (BLS), starting in January 2020.

**Live dashboard:** https://econ8320-final-project-aan8orm9pgknypofte2stv.streamlit.app

## Files

- `collect_data.py`: collects and cleans the BLS data
- `streamlit_app.py`: the dashboard
- `data/labor_data.csv`: the collected data, one row per series and month
- `requirements.txt`: the Python packages needed

## Run it yourself

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python collect_data.py           # optional: refresh the data
streamlit run streamlit_app.py
```

No API key is needed. To use a registered BLS key, set the `BLS_API_KEY`
environment variable before running `collect_data.py`.

## Automatic updates

`.github/workflows/update_data.yml` runs `collect_data.py` daily from the 1st
to the 14th of each month and commits the data only when BLS has published
something new. It can also be started by hand from the Actions tab.
