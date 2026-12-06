# Import libraries
import numpy as np
import pandas as pd
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc

from price_models import data as shows, predict, TEST_LOG_RMSE, DEFAULT_MODEL, FEATURES

# One row per artist and one per venue, from the final model table (09).
# Each of these values is fixed for an artist/venue, so nothing here is estimated.
shows = shows.assign(listings=np.exp(shows["log_listings_vs_venue"] + shows["log_venue_listings"]))


def most_common(s):
    s = s.dropna()
    return s.mode().iloc[0] if len(s) else np.nan


artists = shows.groupby("artist_key").agg(
    artist_name=("artist_name", "first"),
    genre=("genre", most_common),
    log_listeners=("log_listeners", "first"),
    log_plays_per_listener=("log_plays_per_listener", "first"),
    median_price=("price_median", "median"),
    n_in_data=("event_id", "size"),
)
artists["listeners"] = np.exp(artists["log_listeners"])

venues = shows.groupby("venue_key").agg(
    venue=("venue", "first"), city=("city", "first"), state=("state", "first"),
    sg_venue_score=("sg_venue_score", "first"),
    log_venue_listings=("log_venue_listings", "first"),
    log_median_income=("log_median_income", "first"),
    is_vegas=("is_vegas", "first"),
    log_sg_upcoming_events=("log_sg_upcoming_events", "first"),
    n_in_data=("event_id", "size"),
)
venues["venue_listings"] = np.exp(venues["log_venue_listings"])

# Typical artist for each genre (used when no specific artist is chosen)
known = artists[artists["genre"].notna() & (artists["genre"] != "unknown")]
genre_typical = known.groupby("genre").agg(
    log_plays_per_listener=("log_plays_per_listener", "median"),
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


def hour_label(h):
    return f"{(h - 1) % 12 + 1} {'AM' if h < 12 else 'PM'}"


def time_of_day(hour):
    # same groups as 09
    if 6 <= hour <= 16:
        return "early (before 5pm)"
    if 17 <= hour <= 20:
        return "evening (5-8pm)"
    return "late (9pm or later)"


# Prediction
def predict_price(model_name, artist, venue, hour):
    """Run the chosen model for one show. `artist` is a dict of artist fields."""
    row = {
        "sg_venue_score": venue["sg_venue_score"],
        "log_venue_listings": venue["log_venue_listings"],
        "log_median_income": venue["log_median_income"],
        "is_vegas": venue["is_vegas"],
        "log_sg_upcoming_events": venue["log_sg_upcoming_events"],
        # the show has the venue's usual number of listings
        "log_listings_vs_venue": 0.0,
        "log_listeners": artist["log_listeners"],
        "log_plays_per_listener": artist["log_plays_per_listener"],
        "genre": artist["genre"],
        "time_of_day": time_of_day(hour),
    }
    return float(predict(model_name, pd.DataFrame([row])[FEATURES])[0])


# Output card
def result_card(title, price, venue, comparison, model_name):
    rmse = TEST_LOG_RMSE.get(model_name, TEST_LOG_RMSE[DEFAULT_MODEL])
    low, high = price / np.exp(rmse), price * np.exp(rmse)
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
        "Pick a venue and start time, then compare an artist's predicted price "
        "with a typical show in a genre. The model is the one picked at the "
        "top of the page."
    ),

    dbc.Row([
        dbc.Col([
            html.Label("Venue"),
            dcc.Dropdown(
                id="sim-venue", options=venue_options,
                value=venue_options[0]["value"], clearable=False,
                style={"color": "black"}
            ),
        ], md=8),
        dbc.Col([
            html.Label("Start time"),
            dcc.Dropdown(
                id="sim-hour",
                options=[{"label": hour_label(h), "value": h} for h in range(11, 24)],
                value=20, clearable=False, style={"color": "black"}
            ),
        ], md=4),
    ], className="mb-2"),
    html.Small(
        "Day of week, month and days until the show aren't in the final 10 "
        "features (09 found they add almost nothing), so they aren't inputs. "
        "The show is assumed to have the venue's usual number of listings.",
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
    html.Small(id="sim-footnote", className="text-muted"),

], fluid=True)


# Artist side
def artist_result(model_name, artist_key, venue_key, hour):
    a, v = artists.loc[artist_key], venues.loc[venue_key]
    price = predict_price(model_name, a, v, hour)
    return result_card(
        a["artist_name"], price, v,
        f"Actual median across this artist's shows in our data: "
        f"${a['median_price']:,.0f}",
        model_name
    )


# Genre side: typical artist, with popularity from the slider
def genre_result(model_name, genre, pct, venue_key, hour):
    g, v = genre_typical.loc[genre], venues.loc[venue_key]
    in_genre = known[known["genre"] == genre]["listeners"].dropna()
    listeners = float(np.percentile(in_genre, pct))
    artist = g.to_dict()
    artist["genre"] = genre
    artist["log_listeners"] = np.log(listeners)
    price = predict_price(model_name, artist, v, hour)
    return result_card(
        f"Typical {genre} artist ({listeners:,.0f} Last.fm listeners)", price, v,
        f"Actual median across {genre} shows in our data: "
        f"${g['median_price']:,.0f}",
        model_name
    )


@callback(
    Output("sim-artist-out", "children"),
    Input("model-picker", "value"),
    Input("sim-artist", "value"), Input("sim-venue", "value"),
    Input("sim-hour", "value"),
)
def update_artist(model_name, artist, venue, hour):
    if None in (model_name, artist, venue, hour):
        return dbc.Alert("Please fill in every input.", color="warning")
    return artist_result(model_name, artist, venue, hour)


@callback(
    Output("sim-genre-out", "children"),
    Input("model-picker", "value"),
    Input("sim-genre", "value"), Input("sim-pop", "value"),
    Input("sim-venue", "value"), Input("sim-hour", "value"),
)
def update_genre(model_name, genre, pct, venue, hour):
    if None in (model_name, genre, pct, venue, hour):
        return dbc.Alert("Please fill in every input.", color="warning")
    return genre_result(model_name, genre, pct, venue, hour)


@callback(Output("sim-footnote", "children"), Input("model-picker", "value"))
def update_footnote(model_name):
    rmse = TEST_LOG_RMSE.get(model_name, TEST_LOG_RMSE[DEFAULT_MODEL])
    return (
        f"Predictions come from {model_name}. On test shows its typical error is "
        f"a factor of about {np.exp(rmse):.2f}, which is the typical range shown. "
        "Treat results as estimates."
    )
