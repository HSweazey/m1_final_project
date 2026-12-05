"""Build the small data files the app needs, from the full data/ folder.

The full data/ folder is gitignored (it lives locally / on the team Drive), so
the app can't read it on someone else's computer. This script copies just the
columns and summaries the app uses into app2/app_data/, which IS committed.

Re-run it whenever joined_table.csv, model_table_all.csv or
price_history.parquet change:

    python app2/build_app_data.py
"""
from pathlib import Path
import pandas as pd

APP_DIR = Path(__file__).resolve().parent
SRC = APP_DIR.parent / "data"
OUT = APP_DIR / "app_data"
OUT.mkdir(exist_ok=True)

# 1. One row per show (Explore + Simulation pages), with genre from the model table
SHOW_COLS = [
    "event_id", "artist_key", "artist_name", "venue_key", "venue", "city",
    "state", "start_local", "weekday", "price_median", "listings",
    "n_priced_days", "listeners", "log_listeners", "plays_per_listener",
    "n_shows", "n_venues", "years_active", "top_tag", "artist_type", "on_tour",
    "lat", "lon", "median_max_listings", "venue_listings",
    "sg_upcoming_events", "median_income", "venue_tier",
]
shows = pd.read_csv(SRC / "joined_table.csv", usecols=SHOW_COLS).merge(
    pd.read_csv(SRC / "model_table_all.csv", usecols=["event_id", "genre"]),
    on="event_id", how="inner",
)
shows.to_csv(OUT / "shows.csv", index=False)

# 2. Price by days-to-event (When to Buy page). The raw price history is
# ~1.6M rows, so only the per-day summary the page plots is saved.
history = pd.read_parquet(
    SRC / "price_history.parquet",
    columns=["daysToEvent", "medianPrice", "medianPriceBeforeFees",
             "listings", "eventId"],
)
history["daysToEvent"] = pd.to_numeric(history["daysToEvent"], errors="coerce")
history = history[history["daysToEvent"].between(0, 90)]
history = history[history["listings"] >= 3].copy()
for col in ["medianPrice", "medianPriceBeforeFees"]:
    history[col] = pd.to_numeric(history[col], errors="coerce")
    history.loc[history[col] <= 0, col] = float("nan")

daily = history.groupby("daysToEvent").agg(
    price_with_fees=("medianPrice", "median"),
    price_before_fees=("medianPriceBeforeFees", "median"),
    median_listings=("listings", "median"),
    concerts=("eventId", "nunique"),
    observations=("eventId", "size"),
    before_fee_count=("medianPriceBeforeFees", "count"),
    with_fee_count=("medianPrice", "count"),
).reset_index()
daily.to_csv(OUT / "price_by_days.csv", index=False)

print(f"shows.csv: {len(shows):,} rows; price_by_days.csv: {len(daily)} rows")
