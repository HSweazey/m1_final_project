#Import libraries
from dash import html
import dash_bootstrap_components as dbc

from price_models import data, train, test, SCORES, DEFAULT_MODEL

# Headline numbers, computed from the app's copy of 09's model table so they follow the data
N_SHOWS = len(data)
N_ARTISTS = data["artist_key"].nunique()
N_TRAIN, N_TEST = len(train), len(test)
_scores = SCORES.set_index("Model")
BEST_RMSE = _scores.loc[DEFAULT_MODEL, "Test RMSE (log)"]
BEST_R2 = _scores.loc[DEFAULT_MODEL, "Test R²"]
BASE_RMSE = _scores.loc["Baseline (Predict the Average)", "Test RMSE (log)"]


def stat_card(label, value, note=None, n=1):
    """Colored number tile (colors set in assets/theme.css, tile-1 to tile-5)."""
    body = [html.Div(label, className="tile-label"), html.Div(value, className="tile-value")]
    if note:
        body.append(html.Div(note, className="tile-note"))
    return dbc.Col(html.Div(body, className=f"stat-tile tile-{n}"), md=True)


def source_card(name, what, coverage, n=1):
    return dbc.Col(dbc.Card(dbc.CardBody([
        html.H5(name),
        html.P(what, className="mb-1"),
        html.Small(coverage, className="text-muted"),
    ]), className=f"h-100 source-card src-{n}"), md=3)


def question(q, answer, tab):
    return html.Li([
        html.Span(q, className="fw-bold"),
        html.Br(),
        html.Span(answer),
        html.Small(f"  ({tab})", className="text-muted"),
    ], className="mb-2")


def section(title, key, children):
    """One home-page section in its own panel, so sections are easy to tell apart (styled in assets/theme.css)."""
    return html.Section([html.H3(title, className="hp-section-title"), *children],
                        className=f"hp-section hp-{key} h-100")


# Models we actually fit: model, notebook, test RMSE (log) or the main result
methods = [
    ("Linear Regression (OLS)", "11_linear", f"{_scores.loc['Linear (OLS)', 'Test RMSE (log)']:.3f}"),
    ("Ridge / Lasso / Elastic Net", "10A_enet_full, 10B_enet_selected", f"{_scores.loc['Lasso', 'Test RMSE (log)']:.3f}"),
    ("KNN Regression, Gower Distance", "12_knn", f"{_scores.loc['KNN Regression', 'Test RMSE (log)']:.3f}"),
    ("KNN Classification (Genre)", "13_knn_genre", "29% accuracy vs. 19% baseline"),
    ("K-Means (Show Types)", "14_kmeans_show_types", "K = 2: big venues / smaller venues"),
]

#Home page layout
layout = dbc.Container([

    # Headline numbers
    dbc.Row([
        stat_card("Shows", f"{N_SHOWS:,}", "US, Jul–Nov 2026", n=1),
        stat_card("Artists", f"{N_ARTISTS:,}", "grouped in the split", n=2),
        stat_card("Train / test", f"{N_TRAIN:,} / {N_TEST:,}", "split by artist", n=3),
        stat_card("Features", "10 of 18", "selected in 09", n=4),
        stat_card("Best test RMSE (log)", f"{BEST_RMSE:.3f}",
                  f"KNN, R² {BEST_R2:.2f} · baseline {BASE_RMSE:.3f}", n=5),
    ], className="g-3 mt-1"),

    # Problem setup next to the research questions
    dbc.Row([
        dbc.Col(section("Problem Setup", "setup", [
            html.P([
                "One row is one show. Using only what is known about 14 days before the show "
                "(artist, venue, date and time, and the number of resale listings), we predict ",
                html.Code("log_price"),
                ", the log of the show's median Gametime resale price on that day."
            ]),
            html.P(
                "Errors are RMSE on the log scale: an RMSE of 0.48 means a typical prediction is off "
                "by a factor of about e^0.48 ≈ 1.6. The test set is split by artist, so test scores are "
                "for artists the models have never seen."
            ),
            # Row counts from raw snapshots to the final model table
            html.Div("From raw data to model table", className="funnel-label"),
            dbc.Row([
                dbc.Col(html.Div([html.Div(v, className="funnel-value"), html.Div(t, className="funnel-text")],
                                 className="funnel-step"), xs=6, md=3)
                for v, t in [("1.9M", "daily price snapshots"), ("48k", "shows"),
                             ("29.6k", "with a price 14 days out"), (f"{N_SHOWS:,}", "after cleaning and filters")]
            ], className="g-2"),
        ]), lg=6),
        dbc.Col(section("Research Questions", "questions", [
            html.Ol([
                question("What drives a show's resale price?",
                         "Venue score and size, artist popularity and fan devotion, genre, Las Vegas and county "
                         "income. Late shows and shows with more listings than the venue's usual are cheaper.",
                         "Feature Selection"),
                question("How well can we predict it?",
                         f"Not very well: the best model explains about {BEST_R2:.0%} of the variance in log price. "
                         "Linear, penalized and KNN models all land close together, so the limit is the features.",
                         "Model Performance"),
                question("Do shows fall into natural types?",
                         "K-means finds two types: big venues with popular artists "
                         "(median $141) and smaller venues with less popular artists ($95). KNN classification "
                         "gets a show's genre right 29% of the time vs. 19% by chance.",
                         "Concert Clustering"),
            ], className="mb-0"),
        ]), lg=6),
    ], className="g-3 mt-1"),

    # Data sources
    dbc.Row(dbc.Col(section("Data Sources", "data", [
        dbc.Row([
            source_card("Gametime",
                        "Daily resale price snapshots per show (median and minimum price, listings).",
                        "1.9M snapshots, 48k shows (via Rebrowser.net)", n=1),
            source_card("Last.fm",
                        "Artist listeners, plays per listener and tags (collapsed into 11 genres).",
                        "Matched 94% of shows", n=2),
            source_card("SeatGeek",
                        "Venue location, time zone, venue score and upcoming events.",
                        "Matched about 79% of the final shows; the rest use training medians", n=3),
            source_card("US Census",
                        "County median household income (ACS 5-year) from the venue's coordinates.",
                        "Every SeatGeek-matched US venue", n=4),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # Modeling methods
    dbc.Row(dbc.Col(section("Modeling Methods", "methods", [
        dbc.Table([
            html.Thead(html.Tr([html.Th("Method"), html.Th("Notebook"),
                                html.Th("Test RMSE (log) / result", className="text-end")])),
            html.Tbody([
                html.Tr([html.Td(m), html.Td(html.Code(nb)), html.Td(r, className="text-end")])
                for m, nb, r in methods
            ]),
        ], bordered=False, hover=True, size="sm", className="mb-1"),
        html.Small(
            f"Baseline (predict the training average): test RMSE {BASE_RMSE:.3f}. "
            "All models use the same artist-grouped train/test split and 5 CV folds from 09.",
            className="text-muted"
        ),
    ])), className="g-3 mt-1"),

    # Caveats, one per column
    dbc.Row(dbc.Col(section("Caveats", "caveats", [
        dbc.Row([
            dbc.Col(html.P(t, className="caveat mb-0"), md=4)
            for t in [
                "Prices are resale medians from one snapshot about 14 days before each show, "
                "not face value or final sale prices.",
                "Only US shows from four months of data, so month effects can't be separated "
                "from when the data was collected.",
                "With these features, R² tops out around 0.25: most of the variation in price "
                "is not explained by artist, venue and timing.",
            ]
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    html.P(
        "University of Virginia | DS 6021 Predictive Modeling",
        className="text-center text-muted mt-4"
    )

], fluid=True, className="hp-page")
