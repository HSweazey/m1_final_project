# Import libraries
import numpy as np
import pandas as pd
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px

from price_models import data as shows, train, test, predict, NUM_COLS, CAT_COLS, TEST_LOG_RMSE, DEFAULT_MODEL, FEATURES, MODEL_NAMES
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
    log_artist_shows=("log_artist_shows", "first"),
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
    log_artist_shows=("log_artist_shows", "median"),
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
        "log_artist_shows": artist["log_artist_shows"],
        "genre": artist["genre"],
        "time_of_day": time_of_day(hour),
    }
    return float(predict(model_name, pd.DataFrame([row])[FEATURES])[0])


def show_row(artist, venue, hour):
    """The same simulated show as predict_price, as a one-row table."""
    row = {
        "sg_venue_score": venue["sg_venue_score"],
        "log_venue_listings": venue["log_venue_listings"],
        "log_median_income": venue["log_median_income"],
        "is_vegas": venue["is_vegas"],
        "log_sg_upcoming_events": venue["log_sg_upcoming_events"],
        "log_listings_vs_venue": 0.0,
        "log_listeners": artist["log_listeners"],
        "log_plays_per_listener": artist["log_plays_per_listener"],
        "log_artist_shows": artist["log_artist_shows"],
        "genre": artist["genre"],
        "time_of_day": time_of_day(hour),
    }
    return pd.DataFrame([row])[FEATURES]


# What drives a prediction: swap one feature at a time to the value of a typical
# training show and see how much the price moves. Works the same way for every model.
TYPICAL = {c: train[c].median() for c in NUM_COLS}
TYPICAL.update({c: train[c].mode().iloc[0] for c in CAT_COLS})

FEATURE_NAMES = {
    "sg_venue_score": "Venue score (SeatGeek)",
    "log_venue_listings": "Venue size (usual listings)",
    "log_median_income": "County income",
    "is_vegas": "Las Vegas",
    "log_sg_upcoming_events": "Venue's upcoming events",
    "log_listings_vs_venue": "Listings vs. venue's usual",
    "log_listeners": "Artist popularity",
    "log_plays_per_listener": "Fan devotion",
    "log_artist_shows": "Tour size (artist's shows)",
    "genre": "Genre",
    "time_of_day": "Start time",
}


def drivers(model_name, row, top=4):
    """Dollar effect of each feature vs. a typical show, biggest first."""
    price = float(predict(model_name, row)[0])
    effects = []
    for f in FEATURES:
        swapped = row.copy()
        swapped[f] = TYPICAL[f]
        effects.append((FEATURE_NAMES.get(f, f), price - float(predict(model_name, swapped)[0])))
    effects = sorted(effects, key=lambda e: abs(e[1]), reverse=True)[:top]
    return pd.DataFrame(effects, columns=["Feature", "Effect"])


def drivers_chart(model_name, row):
    d = drivers(model_name, row).iloc[::-1]
    d["Label"] = [f"{'+' if e >= 0 else '-'}${abs(e):,.0f}" for e in d["Effect"]]
    fig = px.bar(
        d, x="Effect", y="Feature", orientation="h", text="Label",
        color=np.where(d["Effect"] >= 0, "raises price", "lowers price"),
        color_discrete_map={"raises price": "#1fc6a2", "lowers price": "#f2836b"},
        template=PLOT_TEMPLATE,
    )
    fig.update_layout(height=230, margin=dict(l=170, r=40, t=10, b=60), showlegend=False,
                      xaxis_title="Change in price vs. a typical show ($)", yaxis_title=None)
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_xaxes(title_standoff=14, automargin=True)
    return html.Div([
        html.Div("Top features behind this estimate", className="sub-label mt-3 mb-0"),
        dcc.Graph(figure=fig, config={"displayModeBar": False}),
        html.Small(
            "Each bar is how much the price moves when that one feature is set back to a typical "
            "show's value (the median show in the training data). Green pushes the price up, "
            "coral pulls it down.",
            className="text-muted"
        ),
    ])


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

    # Part 1: simulator
    html.Div([
        html.Div("Part 1", className="part-tag"),
        html.Div([
            html.H3("Price Simulator", className="part-title"),
            html.P("Make up a show that hasn't happened and the model estimates what tickets would resell for. "
                   "Step 1 sets where and when the show is. Then use Step 2a to price a specific artist, "
                   "Step 2b to price a typical artist in a genre, or both side by side. Both use the venue "
                   "and time from Step 1, so changing Step 1 updates both prices.", className="mb-0"),
        ]),
    ], className="part-banner"),

    # Shared inputs for the two simulations
    dbc.Row(dbc.Col(section([html.Span("1", className="step-badge"), "Pick the Venue and Start Time"], "sec-1", [
        html.P(
            "This is where and when the made-up show happens. It feeds both Step 2a and Step 2b below."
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
        dbc.Row([
            dbc.Col(html.P([html.B("Venue matters a lot. "),
                            "Five of the 11 features come from the venue (SeatGeek score, size, county income, "
                            "Las Vegas and upcoming events). For a typical rock/indie artist, the same show "
                            "ranges from about $80 to $150 across venues with the KNN model."],
                           className="caveat mb-0"), md=6),
            dbc.Col(html.P([html.B("Start time matters a little, and only for some models. "),
                            "The linear models price late shows (9pm or later) about 15% lower. KNN barely "
                            "uses start time, so its price usually doesn't change when you move the time."],
                           className="caveat mb-0"), md=6),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # Specific artist next to a typical artist in a genre
    dbc.Row([
        dbc.Col(section([html.Span("2a", className="step-badge"), "Price a Specific Artist"], "sec-2", [
            html.P("Pick any artist in our data to see what they'd sell for at the Step 1 venue and time.",
                   className="small text-muted step-desc"),
            html.Label("Artist", className="input-label"),
            dcc.Dropdown(
                id="sim-artist", options=artist_options,
                value=artist_options[0]["value"], clearable=False,
                placeholder="Search for an artist", style={"color": "black"}
            ),
            html.Div(id="sim-artist-out"),
        ]), lg=6),
        dbc.Col(section([html.Span("2b", className="step-badge"), "Or Price a Typical Artist in a Genre"], "sec-3", [
            html.P("No specific artist in mind? Pick a genre and how popular the artist is, and see a "
                   "typical price at the Step 1 venue and time.", className="small text-muted step-desc"),
            html.Label("Genre", className="input-label"),
            dcc.Dropdown(
                id="sim-genre", options=genre_options, value="rock/indie",
                clearable=False, style={"color": "black"}
            ),
            html.Label("Artist popularity within the genre", className="input-label mt-3"),
            dcc.Slider(
                id="sim-pop", min=5, max=95, step=5, value=50,
                marks={5: "Emerging", 25: "Lesser known", 50: "Typical", 75: "Well known", 95: "Star"}
            ),
            html.Div(id="sim-genre-out"),
        ]), lg=6),
    ], className="g-3 mt-1"),

    # Part 2: fair price estimator on real past shows
    html.Div([
        html.Div("Part 2", className="part-tag part-tag-2"),
        html.Div([
            html.H3("Fair Price Estimator", className="part-title"),
            html.P("Check the model on concerts that already happened. Nothing here is a forecast: "
                   "it shows how close the model's guesses are to real prices.", className="mb-0"),
        ]),
    ], className="part-banner part-banner-2"),

    dbc.Row(dbc.Col(section("Check the Model on a Past Concert", "sec-4", [
        dbc.Row([
            dbc.Col(html.Div([html.Div("1", className="step-num"),
                              html.Div("Pick a concert from our data. These are real past shows whose artists "
                                       "the model never saw while it was learning.")], className="step"), md=4),
            dbc.Col(html.Div([html.Div("2", className="step-num"),
                              html.Div("The model guesses the price from the show's details alone, "
                                       "without seeing what it actually sold for.")], className="step"), md=4),
            dbc.Col(html.Div([html.Div("3", className="step-num"),
                              html.Div("Compare the guess with the real resale price. Change the listings "
                                       "to ask \"what if more or fewer tickets were for sale?\"")], className="step"), md=4),
        ], className="g-3 mb-3"),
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
            "The listings box starts at the real number for that show. The actual price never "
            "changes, since it's what really happened.",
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
                "The simulator prices made-up shows. The fair price estimator only replays past "
                "concerts, to show how far off the model tends to be.",
                className="caveat mb-0"), md=4),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

], fluid=True, className="hp-page")


# Artist side
def artist_result(model_name, artist_key, venue_key, hour):
    a, v = artists.loc[artist_key], venues.loc[venue_key]
    price = predict_price(model_name, a, v, hour)
    return [
        artist_profile(a),
        result_card(
            a["artist_name"], price, v,
            f"Actual median across this artist's shows in our data: "
            f"${a['median_price']:,.0f}",
            model_name
        ),
        drivers_chart(model_name, show_row(a, v, hour)),
    ]


# Genre side: typical artist, with popularity from the slider
def genre_result(model_name, genre, pct, venue_key, hour):
    g, v = genre_typical.loc[genre], venues.loc[venue_key]
    in_genre = known[known["genre"] == genre]["listeners"].dropna()
    listeners = float(np.percentile(in_genre, pct))
    artist = g.to_dict()
    artist["genre"] = genre
    artist["log_listeners"] = np.log(listeners)
    price = predict_price(model_name, artist, v, hour)
    return [
        popularity_guide(genre, pct, listeners),
        result_card(
            f"Typical {genre} artist ({listeners:,.0f} Last.fm listeners)", price, v,
            f"Actual median across {genre} shows in our data: "
            f"${g['median_price']:,.0f}",
            model_name
        ),
        drivers_chart(model_name, show_row(artist, v, hour)),
    ]


def artist_profile(a):
    """The artist's own inputs to the model, next to its genre (fills the space the slider takes in 2b)."""
    genre = a["genre"] if isinstance(a["genre"], str) else "unknown"
    in_genre = known[known["genre"] == genre]
    if pd.notna(a["listeners"]) and len(in_genre):
        pct = f"{(in_genre['listeners'] < a['listeners']).mean() * 100:.0f}th"
    else:
        pct = "n/a"
    plays = np.exp(a["log_plays_per_listener"]) if pd.notna(a["log_plays_per_listener"]) else np.nan
    steps = [
        (short_count(a["listeners"]) if pd.notna(a["listeners"]) else "n/a", "Last.fm listeners"),
        (pct, f"popularity among {genre} artists"),
        (f"{plays:,.0f}" if pd.notna(plays) else "n/a", "plays per listener (fan devotion)"),
        (genre.replace("/", " / "), "genre (from Last.fm tags)"),
        (f"{np.exp(a['log_artist_shows']):,.0f}", "shows listed for the artist (tour size)"),
        (f"{a['n_in_data']:,}", "shows in our data"),
    ]
    return html.Div([
        html.Div("What the model knows about this artist", className="funnel-label"),
        html.Div([html.Div([html.Div(v, className="funnel-value" + (" funnel-value-sm" if len(v) > 8 else "")),
                            html.Div(t, className="funnel-text")],
                           className="funnel-step") for v, t in steps], className="pop-guide"),
        html.Small("These are the artist's own inputs. Everything else comes from the Step 1 venue and time.",
                   className="text-muted d-block mt-1"),
    ], className="mt-3 sim-context")


def short_count(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:,.0f}k"


def popularity_guide(genre, pct, listeners):
    """What the slider means for this genre: listener counts at a few points, plus a real artist near the pick."""
    in_genre = known[known["genre"] == genre].dropna(subset=["listeners"])
    marks = [(5, "Emerging"), (25, "Lesser known"), (50, "Typical"), (75, "Well known"), (95, "Star")]
    steps = [
        html.Div([html.Div(short_count(np.percentile(in_genre["listeners"], p)), className="funnel-value"),
                  html.Div(f"{name} ({p}th)", className="funnel-text")],
                 className="funnel-step" + (" funnel-step-on" if p == pct else ""))
        for p, name in marks
    ]
    nearest = in_genre.iloc[(in_genre["listeners"] - listeners).abs().argsort()[:1]]
    return html.Div([
        html.Div(f"Last.fm listeners for {genre} artists in our data", className="funnel-label"),
        html.Div(steps, className="pop-guide"),
        html.Small(
            f"Your pick: the {pct}th percentile, about {listeners:,.0f} listeners "
            f"(similar to {nearest['artist_name'].iloc[0]}).",
            className="text-muted d-block mt-1"
        ),
    ], className="mt-3 sim-context")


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
