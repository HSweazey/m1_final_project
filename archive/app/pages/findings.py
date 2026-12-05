"""Findings: what drives prices, shown in charts (reusing the group's report charts)."""
import dash
import dash_bootstrap_components as dbc
from dash import html

from archive.app.components import page_hero, panel

dash.register_page(__name__, path="/findings", name="Findings", order=3)

layout = html.Div([
    page_hero("Findings", "What actually drives resale prices, in two or three charts."),
    dbc.Container([
        panel("Coming with the Final Model",
              html.P("These charts come from the final report once the team picks the model.",
                     className="empty-state")),
    ], class_name="page-wrap"),
])
