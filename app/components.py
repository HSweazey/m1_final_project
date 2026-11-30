"""Pieces shared by the story pages, so every page has the same header band and panels."""
import dash_bootstrap_components as dbc
from dash import html


def page_hero(title, sub):
    """Short version of the home page's gradient band: page title + one line."""
    return html.Section(
        dbc.Container([html.H1(title, className="hero-title"), html.P(sub, className="hero-sub")],
                      class_name="hero-inner"),
        className="hero hero-page",
    )


def panel(title, *children, id=None):
    """A rounded white panel with a heading. Give it an `id` to make it a link target
    (e.g. /how-it-works#why-99)."""
    extra = {"id": id} if id else {}
    return html.Section([html.H2(title, className="panel-title"), *children], className="panel", **extra)
