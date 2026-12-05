# Import libraries
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc

# Paths
APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR.parent / "data"
MODEL_DIR = APP_DIR / "models"

# Saved OLS model (a sklearn Pipeline) and the exact columns it expects
model = joblib.load(MODEL_DIR / "ols_model.joblib")
FEATURES = joblib.load(MODEL_DIR / "ols_features.joblib")
CAT_COLS = ["weekday", "is_weekend", "on_tour", "artist_type", "venue_tier",
            "top_tag", "state"]

# The model's typical error on held-out shows (log scale), from Model Performance
TEST_LOG_RMSE = 0.670

# Load one row per show, with genre from the model table
shows = pd.read_csv(
    DATA_DIR / "joined_table.csv",
    usecols=[
        "event_id", "artist_key", "artist_name", "venue_key", "venue", "city",
        "state", "price_median", "n_priced_days", "listeners", "log_listeners",
        "plays_per_listener", "n_shows", "n_venues", "years_active", "top_tag",
        "artist_type", "on_tour", "lat", "lon", "median_max_listings",
        "venue_listings", "sg_upcoming_events", "median_income", "venue_tier"
    ]
).merge(
    pd.read_csv(DATA_DIR / "model_table.csv", usecols=["event_id", "genre"]),
    on="event_id", how="inner"
)


def most_common(s):
    s = s.dropna()
    return s.mode().iloc[0] if len(s) else np.nan


# One row per artist and one per venue. Each of these values is fixed for an
# artist/venue, so nothing here is estimated.
artists = shows.groupby("artist_key").agg(
    artist_name=("artist_name", "first"),
    genre=("genre", most_common),
    listeners=("listeners", "first"),
    log_listeners=("log_listeners", "first"),
    plays_per_listener=("plays_per_listener", "first"),
    n_shows=("n_shows", "first"),
    n_venues=("n_venues", "first"),
    years_active=("years_active", "first"),
    top_tag=("top_tag", "first"),
    artist_type=("artist_type", "first"),
    on_tour=("on_tour", "first"),
    median_price=("price_median", "median"),
    n_in_data=("event_id", "size"),
)

venues = shows.groupby("venue_key").agg(
    venue=("venue", "first"), city=("city", "first"), state=("state", "first"),
    lat=("lat", "first"), lon=("lon", "first"),
    median_income=("median_income", "first"),
    sg_upcoming_events=("sg_upcoming_events", "first"),
    venue_tier=("venue_tier", "first"),
    venue_listings=("venue_listings", "first"),
    median_max_listings=("median_max_listings", "first"),
    n_priced_days=("n_priced_days", "median"),
    n_in_data=("event_id", "size"),
)

# Typical artist for each genre (used when no specific artist is chosen)
known = artists[artists["genre"].notna() & (artists["genre"] != "unknown")]
genre_typical = known.groupby("genre").agg(
    plays_per_listener=("plays_per_listener", "median"),
    n_shows=("n_shows", "median"),
    n_venues=("n_venues", "median"),
    years_active=("years_active", "median"),
    top_tag=("top_tag", most_common),
    artist_type=("artist_type", most_common),
    on_tour=("on_tour", most_common),
    median_price=("median_price", "median"),
)

# Dropdown options
artist_options = [
    {"label": f"{r.artist_name} ({r.n_in_data} show{'s' if r.n_in_data != 1 else ''})",
     "value": k}
    for k, r in artists.sort_values("n_in_data", ascending=False).iterrows()
]
venue_options = [
    {"label": f"{r.venue}, {r.city}, {r.state} ({r.n_in_data} shows)", "value": k}
    for k, r in venues.sort_values("n_in_data", ascending=False).iterrows()
]
genre_options = [{"label": g, "value": g} for g in sorted(genre_typical.index)]

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday"]
WEEKEND_DAYS = {"Friday", "Saturday"}   # how the model defines is_weekend
MONTHS = {7: "July", 8: "August", 9: "September", 10: "October", 11: "November"}


def hour_label(h):
    return f"{(h - 1) % 12 + 1} {'AM' if h < 12 else 'PM'}"


# Prediction
def predict_price(artist, venue, weekday, hour, month, days):
    """Run the saved model for one show. `artist` is a dict of artist fields."""
    row = {
        "month": month,
        "show_hour": hour,
        "days_to_show": days,
        # Tickets for sale come from the venue, not from the user
        "log_listings": np.log1p(venue["venue_listings"]),
        "log_max_listings": np.log1p(venue["median_max_listings"]),
        "n_priced_days": venue["n_priced_days"],
        "log_listeners": artist["log_listeners"],
        "plays_per_listener": artist["plays_per_listener"],
        "log_n_shows": np.log1p(artist["n_shows"]),
        "n_venues": artist["n_venues"],
        "years_active": artist["years_active"],
        "lat": venue["lat"],
        "lon": venue["lon"],
        "log_median_max_listings": np.log1p(venue["median_max_listings"]),
        "sg_upcoming_events": venue["sg_upcoming_events"],
        "median_income": venue["median_income"],
        "weekday": weekday,
        "is_weekend": str(weekday in WEEKEND_DAYS),
        "on_tour": str(bool(artist["on_tour"])),
        "artist_type": artist["artist_type"],
        "venue_tier": venue["venue_tier"],   # used by the model, not shown
        "top_tag": artist["top_tag"],
        "state": venue["state"],
    }
    X = pd.DataFrame([row])[FEATURES]
    X[CAT_COLS] = X[CAT_COLS].astype(object)
    return float(np.exp(model.predict(X)[0]))


# Output card
def result_card(title, price, venue, comparison):
    low, high = price / np.exp(TEST_LOG_RMSE), price * np.exp(TEST_LOG_RMSE)
    return dbc.Card(dbc.CardBody([
        html.Small(title, className="text-muted"),
        html.H2(f"${price:,.0f}"),
        html.P(
            f"Typical range: ${low:,.0f} to ${high:,.0f}",
            className="mb-1"
        ),
        html.Small(comparison, className="text-muted d-block"),
        html.Small(
            f"Tickets listed at this venue (typical): "
            f"{venue['venue_listings']:,.0f}",
            className="text-muted d-block"
        ),
    ]))


# Page layout
layout = dbc.Container([

    html.H2("Price Simulation", className="mt-4"),
    html.P(
        "Pick a venue and show time, then compare an artist's predicted price "
        "with a typical show in a genre."
    ),

    dbc.Row([
        dbc.Col([
            html.Label("Venue"),
            dcc.Dropdown(
                id="sim-venue", options=venue_options,
                value=venue_options[0]["value"], clearable=False,
                style={"color": "black"}
            ),
        ], md=6),
        dbc.Col([
            html.Label("Day of week"),
            dcc.Dropdown(
                id="sim-weekday", options=WEEKDAYS, value="Saturday",
                clearable=False, style={"color": "black"}
            ),
        ], md=2),
        dbc.Col([
            html.Label("Start time"),
            dcc.Dropdown(
                id="sim-hour",
                options=[{"label": hour_label(h), "value": h} for h in range(11, 24)],
                value=20, clearable=False, style={"color": "black"}
            ),
        ], md=2),
        dbc.Col([
            html.Label("Month"),
            dcc.Dropdown(
                id="sim-month",
                options=[{"label": n, "value": m} for m, n in MONTHS.items()],
                value=9, clearable=False, style={"color": "black"}
            ),
        ], md=2),
    ], className="mb-3"),

    html.Label("Days until the show"),
    dcc.Slider(
        id="sim-days", min=10, max=18, step=1, value=14,
        marks={d: str(d) for d in range(10, 19)}
    ),
    html.Small(
        "The model was trained on shows 10 to 18 days out, from July to "
        "November, so inputs are limited to that range.",
        className="text-muted"
    ),

    html.Hr(),

    dbc.Row([

        dbc.Col([
            html.H4("Artist"),
            dcc.Dropdown(
                id="sim-artist", options=artist_options,
                value=artist_options[0]["value"], clearable=False,
                placeholder="Search for an artist", style={"color": "black"}
            ),
            html.Div(id="sim-artist-out", className="mt-3"),
        ], md=6),

        dbc.Col([
            html.H4("Genre"),
            dcc.Dropdown(
                id="sim-genre", options=genre_options, value="rock/indie",
                clearable=False, style={"color": "black"}
            ),
            html.Label("Artist popularity within the genre", className="mt-3"),
            dcc.Slider(
                id="sim-pop", min=5, max=95, step=5, value=50,
                marks={5: "Emerging", 50: "Typical", 95: "Star"}
            ),
            html.Div(id="sim-genre-out", className="mt-3"),
        ], md=6),

    ]),

    html.Hr(),
    html.Small(
        "Predictions come from the OLS model, which explains about 27% of the "
        "variation in price on new shows. Treat results as estimates.",
        className="text-muted"
    ),

], fluid=True)


# Artist side
def artist_result(artist_key, venue_key, weekday, hour, month, days):
    a, v = artists.loc[artist_key], venues.loc[venue_key]
    price = predict_price(a, v, weekday, hour, month, days)
    return result_card(
        a["artist_name"], price, v,
        f"Actual median across this artist's shows in our data: "
        f"${a['median_price']:,.0f}"
    )


# Genre side: typical artist, with popularity from the slider
def genre_result(genre, pct, venue_key, weekday, hour, month, days):
    g, v = genre_typical.loc[genre], venues.loc[venue_key]
    in_genre = known[known["genre"] == genre]["listeners"].dropna()
    listeners = float(np.percentile(in_genre, pct))
    artist = g.to_dict()
    artist["log_listeners"] = np.log1p(listeners)
    price = predict_price(artist, v, weekday, hour, month, days)
    return result_card(
        f"Typical {genre} artist ({listeners:,.0f} Last.fm listeners)", price, v,
        f"Actual median across {genre} shows in our data: "
        f"${g['median_price']:,.0f}"
    )


@callback(
    Output("sim-artist-out", "children"),
    Input("sim-artist", "value"), Input("sim-venue", "value"),
    Input("sim-weekday", "value"), Input("sim-hour", "value"),
    Input("sim-month", "value"), Input("sim-days", "value"),
)
def update_artist(artist, venue, weekday, hour, month, days):
    if None in (artist, venue, weekday, hour, month, days):
        return dbc.Alert("Please fill in every input.", color="warning")
    return artist_result(artist, venue, weekday, hour, month, days)


@callback(
    Output("sim-genre-out", "children"),
    Input("sim-genre", "value"), Input("sim-pop", "value"),
    Input("sim-venue", "value"), Input("sim-weekday", "value"),
    Input("sim-hour", "value"), Input("sim-month", "value"),
    Input("sim-days", "value"),
)
def update_genre(genre, pct, venue, weekday, hour, month, days):
    if None in (genre, pct, venue, weekday, hour, month, days):
        return dbc.Alert("Please fill in every input.", color="warning")
    return genre_result(genre, pct, venue, weekday, hour, month, days)
