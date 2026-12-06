# Import libraries
import numpy as np
import pandas as pd
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px

from price_models import data as shows, test, predict, TEST_LOG_RMSE, DEFAULT_MODEL, FEATURES, MODEL_NAMES
from theme import PLOT_TEMPLATE, INK
from pages.home import section, stat_card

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
        html.H2(f"${price:,.0f}", className="sim-price"),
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
    ]), className="mt-3")


# Fair price estimator (was its own tab): test-set shows, so the models never saw these artists
fair_shows = test.copy().sort_values(["name", "start_local"]).reset_index(drop=True)
fair_shows["listings"] = np.exp(fair_shows["log_listings_vs_venue"] + fair_shows["log_venue_listings"]).round().astype(int)

fair_options = [
    {"label": f"{row['name']} — {row['venue']}, {row['city']}, {row['state']} ({str(row['start_local'])[:10]})",
     "value": i}
    for i, row in fair_shows.iterrows()
]


def fair_row(concert, listings):
    """The chosen test show, with its listings replaced by the input value."""
    row = fair_shows.loc[[concert]].copy()
    row["log_listings_vs_venue"] = np.log(listings) - row["log_venue_listings"]
    return row


# Page layout
layout = dbc.Container([

    # Headline tiles (the first one follows the model picker)
    dbc.Row([
        stat_card("Model in use", html.Span(id="sim-model-name"), "picked at the top of the page", n=5),
        stat_card("Typical error", html.Span(id="sim-model-error"), "factor, on test shows", n=2),
        stat_card("Artists to pick from", f"{len(artists):,}", "every artist in the data", n=3),
        stat_card("Venues to pick from", f"{len(venues):,}", "every venue in the data", n=1),
    ], className="g-3 mt-1"),

    # Shared inputs for the two simulations
    dbc.Row(dbc.Col(section("Show Setup", "sec-1", [
        html.P(
            "Pick a venue and start time, then compare an artist's predicted price "
            "with a typical show in a genre at that venue."
        ),
        dbc.Row([
            dbc.Col([
                html.Label("Venue", className="input-label"),
                dcc.Dropdown(
                    id="sim-venue", options=venue_options,
                    value=venue_options[0]["value"], clearable=False,
                    style={"color": "black"}
                ),
            ], md=8),
            dbc.Col([
                html.Label("Start time", className="input-label"),
                dcc.Dropdown(
                    id="sim-hour",
                    options=[{"label": hour_label(h), "value": h} for h in range(11, 24)],
                    value=20, clearable=False, style={"color": "black"}
                ),
            ], md=4),
        ], className="g-3 mb-2"),
        html.Small(
            "Day of week, month and days until the show aren't in the final 10 "
            "features (09 found they add almost nothing), so they aren't inputs. "
            "The show is assumed to have the venue's usual number of listings.",
            className="text-muted"
        ),
    ])), className="g-3 mt-1"),

    # Specific artist next to a typical artist in a genre
    dbc.Row([
        dbc.Col(section("Specific Artist", "sec-2", [
            html.Label("Artist", className="input-label"),
            dcc.Dropdown(
                id="sim-artist", options=artist_options,
                value=artist_options[0]["value"], clearable=False,
                placeholder="Search for an artist", style={"color": "black"}
            ),
            html.Div(id="sim-artist-out"),
        ]), lg=6),
        dbc.Col(section("Typical Artist in a Genre", "sec-3", [
            html.Label("Genre", className="input-label"),
            dcc.Dropdown(
                id="sim-genre", options=genre_options, value="rock/indie",
                clearable=False, style={"color": "black"}
            ),
            html.Label("Artist popularity within the genre", className="input-label mt-3"),
            dcc.Slider(
                id="sim-pop", min=5, max=95, step=5, value=50,
                marks={5: "Emerging", 50: "Typical", 95: "Star"}
            ),
            html.Div(id="sim-genre-out"),
        ]), lg=6),
    ], className="g-3 mt-1"),

    # Fair price estimator on real test shows
    dbc.Row(dbc.Col(section("Fair Price Estimator: Check a Real Show", "sec-4", [
        html.P(
            "Pick a show from the test set (artists the models never saw) and compare the "
            "model's estimate with what the show actually sold for. Change the listings to see "
            "a what-if estimate; the actual price stays historical."
        ),
        dbc.Row([
            dbc.Col([
                html.Label("Concert", className="input-label"),
                dcc.Dropdown(id="fair-concert", options=fair_options, value=0,
                             clearable=False, style={"color": "black"}),
            ], md=8),
            dbc.Col([
                html.Label("Number of ticket listings", className="input-label"),
                dbc.Input(id="fair-listings", type="number", min=1,
                          value=int(fair_shows.loc[0, "listings"])),
            ], md=4),
        ], className="g-3 mb-1"),
        html.Small(
            "Changing the listings changes how this show's supply compares with "
            "the venue's usual (log_listings_vs_venue).",
            className="text-muted"
        ),
        html.Div(id="fair-price-output", className="mt-3"),
        dbc.Row([
            dbc.Col([
                html.Div("Concert information", className="sub-label"),
                html.Div(id="fair-concert-info"),
            ], lg=5),
            dbc.Col([
                html.Div("Price predictions across models", className="sub-label"),
                dcc.Graph(id="fair-model-comparison", config={"displayModeBar": False}),
                html.Small("The dashed line is the actual median resale price.",
                           className="text-muted"),
            ], lg=7),
        ], className="g-3 mt-1"),
    ])), className="g-3 mt-1"),

    # How to read the numbers
    dbc.Row(dbc.Col(section("How to Read These Estimates", "sec-5", [
        dbc.Row([
            dbc.Col(html.P(id="sim-footnote", className="caveat mb-0"), md=4),
            dbc.Col(html.P(
                "Every model predicts log price, so estimates are typical (median-like) "
                "resale prices, not guaranteed market values.",
                className="caveat mb-0"), md=4),
            dbc.Col(html.P(
                "Simulated shows assume the venue's usual number of listings; the fair price "
                "check uses each test show's real listings unless you change them.",
                className="caveat mb-0"), md=4),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

], fluid=True, className="hp-page")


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


@callback(
    Output("sim-footnote", "children"),
    Output("sim-model-name", "children"),
    Output("sim-model-error", "children"),
    Input("model-picker", "value"),
)
def update_footnote(model_name):
    rmse = TEST_LOG_RMSE.get(model_name, TEST_LOG_RMSE[DEFAULT_MODEL])
    note = (
        f"Predictions come from {model_name}. On test shows its typical error is "
        f"a factor of about {np.exp(rmse):.2f}, which is the typical range shown."
    )
    return note, model_name, f"×{np.exp(rmse):.2f}"


# Fair price estimator callbacks

# Reset the listings to the show's real value when the concert changes
@callback(Output("fair-listings", "value"), Input("fair-concert", "value"))
def update_inputs(concert):
    return int(fair_shows.loc[concert, "listings"])


# Estimate, actual price and the difference, as four tiles
@callback(
    Output("fair-price-output", "children"),
    Input("fair-concert", "value"),
    Input("fair-listings", "value"),
    Input("model-picker", "value"),
)
def fair_price_tiles(concert, listings, model_name):
    if concert is None or listings is None or listings < 1:
        return dbc.Alert("Please enter valid values.", color="warning")

    row = fair_row(concert, listings)
    predicted_price = float(predict(model_name, row)[0])
    actual_price = float(row["price_median"].iloc[0])
    difference = actual_price - predicted_price
    percent_difference = difference / predicted_price * 100

    return dbc.Row([
        stat_card("Estimated price", f"${predicted_price:,.2f}", model_name, n=2),
        stat_card("Actual median resale", f"${actual_price:,.2f}", "about 14 days out", n=3),
        stat_card("Actual minus estimated", f"{'+' if difference >= 0 else '-'}${abs(difference):,.2f}",
                  "above the estimate" if difference > 0 else "below the estimate", n=1),
        stat_card("Percentage difference", f"{percent_difference:+.1f}%", "of the estimate", n=4),
    ], className="g-3")


# Concert information table
@callback(Output("fair-concert-info", "children"), Input("fair-concert", "value"))
def update_concert_info(concert):
    if concert is None:
        return dbc.Alert("Please select a concert.", color="warning")

    row = fair_shows.loc[concert]
    concert_info = pd.DataFrame({
        "Concert Details": ["Show", "Artist", "Genre", "Venue", "Location", "Concert Date", "Listings (actual)"],
        "Information": [
            row["name"], row["artist_name"], row["genre"], row["venue"],
            f"{row['city']}, {row['state']}", str(row["start_local"])[:10], f"{row['listings']:,}",
        ],
    })
    return dbc.Table.from_dataframe(concert_info, bordered=False, hover=True, size="sm", responsive=True)


# Every model's estimate for the same show
@callback(
    Output("fair-model-comparison", "figure"),
    Input("fair-concert", "value"),
    Input("fair-listings", "value"),
    Input("model-picker", "value"),
    # redraw when the tab is opened: a chart drawn while its tab is hidden loses its axis labels
    Input("tabs", "active_tab"),
)
def update_model_comparison(concert, listings, model_name, _tab):
    if concert is None or listings is None or listings < 1:
        return px.bar(title="Please enter valid values", template=PLOT_TEMPLATE)

    row = fair_row(concert, listings)
    actual_price = float(row["price_median"].iloc[0])

    comparison = pd.DataFrame({
        "Model": MODEL_NAMES,
        "Estimated Price ($)": [float(predict(m, row)[0]) for m in MODEL_NAMES],
        "Selection": ["Selected model" if m == model_name else "Other models" for m in MODEL_NAMES],
    })

    fig = px.bar(
        comparison, x="Estimated Price ($)", y="Model", color="Selection", orientation="h",
        template=PLOT_TEMPLATE, text_auto="$.0f",
        color_discrete_map={"Selected model": "#18a3bf", "Other models": "#b9c7cc"},
    )
    fig.add_vline(x=actual_price, line_dash="dash", line_color=INK,
                  annotation_text=f"Actual: ${actual_price:,.2f}")
    fig.update_layout(height=300, margin=dict(l=130, r=20, t=30, b=50),  # fixed margins so labels show even if drawn in a hidden tab
                      legend=dict(orientation="h", y=1.12, x=0, title=None),
                      yaxis_title=None)
    return fig
