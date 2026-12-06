#Import libraries
from pathlib import Path
import pandas as pd
import plotly.express as px
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE

# Load one row per show (prices, artist popularity, venue supply and genre).
# app_data/ is committed to the repo; rebuild it with app2/build_app_data.py.
DATA_DIR = Path(__file__).resolve().parents[1] / "app_data"

df = pd.read_csv(DATA_DIR / "shows.csv")
df = df.dropna(subset=["price_median"])
df["start_local"] = pd.to_datetime(df["start_local"])

SUPPLY_LABELS = ["1-10", "11-25", "26-60", "60+"]


def venue_supply_bins(venue_listings):
    """Group each show into a bucket by how many tickets its venue has listed."""
    # Fixed cutoffs (not quartiles) so a bucket means the same thing for every
    # genre. venue_listings is skewed (median 12, max 383), so the top bucket
    # is open-ended.
    return pd.cut(
        venue_listings, bins=[0, 10, 25, 60, float("inf")], labels=SUPPLY_LABELS
    )


df["supply_bin"] = venue_supply_bins(df["venue_listings"])

# Dropdown options
genre_options = sorted(g for g in df["genre"].dropna().unique() if g != "unknown")

artist_counts = (
    df.groupby(["artist_key", "artist_name"]).size()
    .reset_index(name="n").sort_values("n", ascending=False)
)
artist_options = [
    {"label": f"{r.artist_name} ({r.n} show{'s' if r.n != 1 else ''})",
     "value": r.artist_key}
    for r in artist_counts.itertuples()
]


# Small helpers
def style(fig):
    fig.update_layout(
        template=PLOT_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        margin=dict(l=10, r=10, t=40, b=10),
        height=300
    )
    return fig


def stat_card(title, value):
    return dbc.Col(dbc.Card(dbc.CardBody([
        html.Small(title, className="text-muted"),
        html.H4(value)
    ])), md=4)


def empty_msg(text):
    return html.P(text, className="text-muted mt-3")

# Median ticket price by genre
genre_data = (
    df[df["genre"] != "unknown"]
    .groupby("genre")["price_median"]
    .agg(["median", "size"])
    .reset_index()
    .sort_values("median")
)

genre_price_fig = style(px.bar(
    genre_data,
    x="median",
    y="genre",
    orientation="h",
    title="Median Ticket Price by Genre",
    labels={
        "median": "Median Price ($)",
        "genre": "Genre",
        "size": "Number of Shows"
    },
    hover_data=["size"]
))

# Genre view
def genre_view(genre):
    sub = df[df["genre"] == genre]
    if sub.empty:
        return empty_msg("Pick a genre to see its market.")

    cap = sub["price_median"].quantile(0.99)
    hist = style(px.histogram(
        sub[sub["price_median"] <= cap], x="price_median", nbins=40,
        title="Distribution of median ticket price",
        labels={"price_median": "Median price ($)"}
    ))

    scatter = style(px.scatter(
        sub.dropna(subset=["listeners"]), x="listeners", y="price_median",
        log_x=True, opacity=0.5, hover_name="artist_name",
        title="Artist popularity vs ticket price",
        labels={"listeners": "Last.fm listeners", "price_median": "Median price ($)"}
    ))

    box = style(px.box(
        sub.dropna(subset=["supply_bin"]), x="supply_bin", y="price_median",
        category_orders={"supply_bin": SUPPLY_LABELS},
        title="Ticket price vs tickets listed at the venue",
        labels={"supply_bin": "Venue ticket supply", "price_median": "Median price ($)"}
    ))

    return [
        dbc.Row([
            stat_card("Concerts", f"{len(sub):,}"),
            stat_card("Median price", f"${sub['price_median'].median():,.0f}"),
            stat_card("Average price", f"${sub['price_median'].mean():,.0f}"),
        ], className="mb-3"),
        dcc.Graph(figure=hist),
        dcc.Graph(figure=scatter),
        dcc.Graph(figure=box),
    ]


# Artist view
def artist_view(artist_key):
    sub = df[df["artist_key"] == artist_key].sort_values("start_local")
    if sub.empty:
        return empty_msg("Pick an artist to see their shows.")

    genre = sub["genre"].iloc[0]
    genre_median = df.loc[df["genre"] == genre, "price_median"].median()

# Comparing artist and genre (median prices)
    comparison = pd.DataFrame({
        "Category": ["Selected Artist", f"Genre: {genre}"],
        "Median Price": [
            sub["price_median"].median(),
            genre_median
        ]
    })

    comparison_fig = style(px.bar(
        comparison,
        x="Median Price",
        y="Category",
        orientation="h",
        color="Category",
        title="Artist vs. Genre Median Ticket Price",
        labels={"Median Price": "Median Price ($)"}
    ))

    comparison_fig.update_layout(showlegend=False)
    rows = [
        html.Tr([
            html.Td(r.start_local.strftime("%b %d, %Y")),
            html.Td(r.venue),
            html.Td(f"{r.city}, {r.state}"),
            html.Td(f"${r.price_median:,.0f}"),
            html.Td("-" if pd.isna(r.listings) else f"{int(r.listings):,}"),
        ])
        for r in sub.head(25).itertuples()
    ]

    return [
        dbc.Row([
            stat_card("Shows", f"{len(sub):,}"),
            stat_card("Median price", f"${sub['price_median'].median():,.0f}"),
            stat_card("Average price", f"${sub['price_median'].mean():,.0f}"),
        ], className="mb-3"),
        html.P(
            f"Genre: {genre}. Typical {genre} show median: ${genre_median:,.0f}.",
            className="text-muted"
        ),

        dcc.Graph(figure=comparison_fig),

        dbc.Table([
            html.Thead(html.Tr([html.Th(h) for h in
                                ["Date", "Venue", "City", "Median price", "Listings"]])),
            html.Tbody(rows)
        ], bordered=False, hover=True, size="sm"),
        html.Small(
            f"Showing {min(len(sub), 25)} of {len(sub)} shows.",
            className="text-muted"
        ),
    ]


# Page layout
layout = dbc.Container([

    html.H2("Explore Data", className="mt-4"),
    html.P("Look at the resale market by genre or by artist."),
    html.Hr(),

# Genre comparison between genres dropdown
html.H4("Compare Genres"),

dcc.Dropdown(
    id="ex-compare-genres",
    options=[
        {"label": g, "value": g}
        for g in genre_options
    ],
    multi=True,
    placeholder="All genres",
    style={"color": "black"}
),

# Genre price comparison between genres graph
dcc.Graph(id="ex-genre-comparison", figure=genre_price_fig),
dcc.Graph(id="ex-genre-boxplot"),
html.Hr(),

    dbc.Row([

        dbc.Col([
            html.H4("By Genre"),
            dcc.Dropdown(
                id="ex-genre",
                options=[{"label": g, "value": g} for g in genre_options],
                value="rock/indie", clearable=False,
                style={"color": "black"}
            ),
            html.Div(id="ex-genre-out", className="mt-3")
        ], md=6),

        dbc.Col([
            html.H4("By Artist"),
            dcc.Dropdown(
                id="ex-artist",
                options=artist_options,
                value=artist_options[0]["value"], clearable=False,
                placeholder="Search for an artist",
                style={"color": "black"}
            ),
            html.Div(id="ex-artist-out", className="mt-3")
        ], md=6),

    ])

], fluid=True)


@callback(Output("ex-genre-out", "children"), Input("ex-genre", "value"))
def update_genre(genre):
    return genre_view(genre)


@callback(Output("ex-artist-out", "children"), Input("ex-artist", "value"))
def update_artist(artist_key):
    return artist_view(artist_key)

#genre comparison graph/chart
@callback(
    Output("ex-genre-comparison", "figure"),
    Input("ex-compare-genres", "value")
)
def update_genre_comparison(selected_genres):

    filtered = genre_data.copy()

    if selected_genres:
        filtered = filtered[
            filtered["genre"].isin(selected_genres)
        ]

    fig = style(px.bar(
        filtered,
        x="median",
        y="genre",
        orientation="h",
        title="Median Ticket Price by Genre",
        labels={
            "median": "Median Price ($)",
            "genre": "Genre",
            "size": "Number of Shows"
        },
        hover_data=["size"]
    ))

    return fig

# Ticket price distribution by genre
@callback(
    Output("ex-genre-boxplot", "figure"),
    Input("ex-compare-genres", "value")
)
def update_genre_boxplot(selected_genres):

    filtered = df[df["genre"].isin(genre_options)].copy()

    if selected_genres:
        filtered = filtered[
            filtered["genre"].isin(selected_genres)
        ]

    fig = style(px.box(
        filtered,
        x="genre",
        y="price_median",
        title="Ticket Price Distribution by Genre",
        labels={
            "genre": "Music Genre",
            "price_median": "Ticket Price ($)"
        }
    ))

    return fig