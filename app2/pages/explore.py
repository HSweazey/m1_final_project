#Import libraries
from pathlib import Path
import pandas as pd
import plotly.express as px
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE, COLORS
from pages.home import section, stat_card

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
def style(fig, height=320):
    fig.update_layout(
        template=PLOT_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        margin=dict(l=60, r=20, t=50, b=60),
        title_x=0, title_font_size=15,
        height=height,
        showlegend=False,
    )
    fig.update_xaxes(automargin=True, title_standoff=12)
    fig.update_yaxes(automargin=True, title_standoff=12)
    return fig


def cap_prices(fig, prices):
    """Cut the y axis at the 99th percentile so the boxes aren't squashed by a few very expensive shows."""
    fig.update_yaxes(range=[0, prices.quantile(0.99) * 1.05])
    return fig


def chart(fig, notes):
    """A chart with a short note under it on what it shows and why it's here."""
    return html.Div([
        dcc.Graph(figure=fig, config={"displayModeBar": False}) if fig is not None else None,
        html.Ul([html.Li(n) for n in notes], className="chart-note"),
    ], className="chart-block")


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
    title="Median ticket price by genre",
    labels={
        "median": "Median price ($)",
        "genre": "",
        "size": "Number of shows"
    },
    hover_data=["size"],
    color_discrete_sequence=[COLORS[0]],
), height=380)

# Genre view
def genre_view(genre):
    sub = df[df["genre"] == genre]
    if sub.empty:
        return empty_msg("Pick a genre to see its market.")

    cap = sub["price_median"].quantile(0.99)
    hist = style(px.histogram(
        sub[sub["price_median"] <= cap], x="price_median", nbins=40,
        title="Distribution of median ticket price",
        labels={"price_median": "Median price ($)"},
        color_discrete_sequence=[COLORS[0]],
    ))
    hist.update_yaxes(title="Shows")

    scatter = style(px.scatter(
        sub.dropna(subset=["listeners"]), x="listeners", y="price_median",
        log_x=True, opacity=0.45, hover_name="artist_name",
        title="Artist popularity vs. ticket price",
        labels={"listeners": "Last.fm listeners (log scale)", "price_median": "Median price ($)"},
        color_discrete_sequence=[COLORS[1]],
    ))
    cap_prices(scatter, sub["price_median"])

    box = style(px.box(
        sub.dropna(subset=["supply_bin"]), x="supply_bin", y="price_median",
        category_orders={"supply_bin": SUPPLY_LABELS},
        title="Ticket price vs. tickets listed at the venue",
        labels={"supply_bin": "Venue ticket supply (typical listings)", "price_median": "Median price ($)"},
        color_discrete_sequence=[COLORS[2]],
    ))
    cap_prices(box, sub["price_median"])

    return [
        dbc.Row([
            stat_card("Concerts", f"{len(sub):,}", n=2),
            stat_card("Median price", f"${sub['price_median'].median():,.0f}", n=3),
            stat_card("Average price", f"${sub['price_median'].mean():,.0f}", n=4),
        ], className="g-3 mb-3"),
        chart(hist, [
            "How this genre's show prices are spread out (top 1% of prices left off).",
            "Prices are right-skewed: most shows are cheap and a few are very expensive, "
            "which is why the models predict log price.",
        ]),
        chart(scatter, [
            "Each dot is one show. More Last.fm listeners usually means a higher price.",
            "The cloud is wide, so popularity alone leaves a lot unexplained.",
        ]),
        chart(box, [
            "Shows grouped by how many tickets their venue usually has listed (a stand-in for venue size).",
            "Venues with more listings tend to be bigger and pricier, which is why venue "
            "listings is one of the 10 features.",
        ]),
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
        "Category": ["This artist", f"All {genre} shows"],
        "Median Price": [sub["price_median"].median(), genre_median],
    })

    comparison_fig = style(px.bar(
        comparison, x="Median Price", y="Category", orientation="h",
        color="Category", text_auto="$.0f",
        title="Artist vs. genre median ticket price",
        labels={"Median Price": "Median price ($)", "Category": ""},
        color_discrete_sequence=[COLORS[1], COLORS[0]],
    ), height=240)

    rows = [
        html.Tr([
            html.Td(r.start_local.strftime("%b %d, %Y"), className="text-nowrap"),
            html.Td(r.venue),
            html.Td(f"{r.city}, {r.state}"),
            html.Td(f"${r.price_median:,.0f}", className="text-end"),
            html.Td("-" if pd.isna(r.listings) else f"{int(r.listings):,}", className="text-end"),
        ])
        for r in sub.itertuples()
    ]

    return [
        dbc.Row([
            stat_card("Shows", f"{len(sub):,}", n=2),
            stat_card("Median price", f"${sub['price_median'].median():,.0f}", n=3),
            stat_card("Average price", f"${sub['price_median'].mean():,.0f}", n=4),
        ], className="g-3 mb-3"),
        chart(comparison_fig, [
            f"This artist's median show price next to the median for {genre} shows (${genre_median:,.0f}).",
            "A big gap means the artist itself matters, beyond its genre.",
        ]),
        html.Div("Every show by this artist", className="sub-label mt-2"),
        html.Div(dbc.Table([
            html.Thead(html.Tr([html.Th("Date"), html.Th("Venue"), html.Th("City"),
                                html.Th("Median price", className="text-end"),
                                html.Th("Listings", className="text-end")])),
            html.Tbody(rows)
        ], bordered=False, hover=True, size="sm", className="mb-0"), className="scroll-table"),
        html.Small(
            f"{len(sub)} shows. Prices are the median resale price about 14 days before each show.",
            className="text-muted"
        ),
    ]


# Page layout
layout = dbc.Container([

    # Genre comparison across all (or picked) genres
    dbc.Row(dbc.Col(section("Compare Genres", "sec-1", [
        html.P(
            "How resale prices differ by genre. Pick genres to compare, or leave the box empty "
            "to see all of them. The \"unknown\" genre (artists with no usable Last.fm tags) is left out."
        ),
        dcc.Dropdown(
            id="ex-compare-genres",
            options=[{"label": g, "value": g} for g in genre_options],
            multi=True, placeholder="All genres", style={"color": "black"}
        ),
        dbc.Row([
            dbc.Col(html.Div([
                dcc.Graph(id="ex-genre-comparison", figure=genre_price_fig, config={"displayModeBar": False}),
                html.Ul([
                    html.Li("The typical (median) show price in each genre. Hover to see how many shows it's based on."),
                    html.Li("Genre is one of the 10 model features; these gaps are part of what it picks up."),
                ], className="chart-note"),
            ], className="chart-block"), lg=6),
            dbc.Col(html.Div([
                dcc.Graph(id="ex-genre-boxplot", config={"displayModeBar": False}),
                html.Ul([
                    html.Li("The full spread of prices in each genre: the box holds the middle half of shows, "
                            "the line is the median."),
                    html.Li("The boxes overlap a lot, so genre alone can't tell you much about one show's price. "
                            "The axis stops at the 99th percentile."),
                ], className="chart-note"),
            ], className="chart-block"), lg=6),
        ], className="g-3 mt-1"),
    ])), className="g-3 mt-1"),

    # One genre next to one artist
    dbc.Row([
        dbc.Col(section("By Genre", "sec-2", [
            dcc.Dropdown(
                id="ex-genre",
                options=[{"label": g, "value": g} for g in genre_options],
                value="rock/indie", clearable=False, style={"color": "black"}
            ),
            html.Div(id="ex-genre-out", className="mt-3"),
        ]), lg=6),
        dbc.Col(section("By Artist", "sec-3", [
            dcc.Dropdown(
                id="ex-artist", options=artist_options,
                value=artist_options[0]["value"], clearable=False,
                placeholder="Search for an artist", style={"color": "black"}
            ),
            html.Div(id="ex-artist-out", className="mt-3"),
        ]), lg=6),
    ], className="g-3 mt-1"),

], fluid=True, className="hp-page")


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
        title="Median ticket price by genre",
        labels={
            "median": "Median price ($)",
            "genre": "",
            "size": "Number of shows"
        },
        hover_data=["size"],
        color_discrete_sequence=[COLORS[0]],
    ), height=380)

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
        title="Ticket price distribution by genre",
        labels={
            "genre": "Genre",
            "price_median": "Median price ($)"
        },
        color_discrete_sequence=[COLORS[0]],
    ), height=380)
    fig.update_xaxes(tickangle=-35)
    cap_prices(fig, filtered["price_median"])

    return fig