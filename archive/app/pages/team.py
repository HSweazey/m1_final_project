"""Team: who did what, with links."""
import dash
import dash_bootstrap_components as dbc
from dash import html

from archive.app.components import page_hero, panel

dash.register_page(__name__, path="/team", name="Team", order=4)

layout = html.Div([
    page_hero("Team", "Who built what."),
    dbc.Container([
        panel("Members",
              html.P("Names, roles and links go here, in alphabetical order by last name.",
                     className="empty-state")),
    ], class_name="page-wrap"),
])
