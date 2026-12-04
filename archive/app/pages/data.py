"""The data: Gametime, SeatGeek, Last.fm, Census, and how they were cleaned and joined.
Numbers come from the saved outputs of notebooks 03-07."""
import dash
import dash_bootstrap_components as dbc
from dash import html

from archive.app.components import page_hero, panel

dash.register_page(__name__, path="/data", name="The Data", order=2)

SOURCES = [
    ("Gametime (via Rebrowser)", "Daily resale prices for every show: the price we predict.", "1.91M daily rows"),
    ("SeatGeek", "Where each venue is and how popular it is.", "78% of venues matched"),
    ("Last.fm", "How popular each artist is and what genre they play.", "87% of artists found"),
    ("U.S. Census", "Median household income in the venue's county.", "71% of venues"),
]

# How the show count narrows from the raw data to the modelling set (03_build_shows, 07_joined_table)
FUNNEL = [
    ("Shows in the Gametime data", 48_048),
    ("With a price about 14 days out", 29_613),
    ("US concerts with 3+ tickets listed, after cleaning", 15_084),
]


def funnel():
    top = FUNNEL[0][1]
    return html.Div([
        html.Div([
            html.Div([html.Span(label), html.Span(f"{n:,}", className="funnel-count")], className="funnel-head"),
            html.Div(className="funnel-bar", style={"width": f"{n / top * 100:.1f}%"}),
        ], className="funnel-row")
        for label, n in FUNNEL
    ], className="funnel")


layout = html.Div([
    page_hero("The Data", "Four public sources, joined into one row per show."),
    dbc.Container([
        panel("Sources", html.Div([
            html.Div([html.Span(name, className="source-name"), html.Span(what, className="source-what"),
                      html.Span(stat, className="source-stat")], className="source")
            for name, what, stat in SOURCES
        ], className="sources")),
        panel("From Raw Listings to a Clean Table", funnel()),
    ], class_name="page-wrap"),
])
