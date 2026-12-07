# Shared building blocks for the tab layouts (styling lives in assets/theme.css)
from dash import html, dcc
import dash_bootstrap_components as dbc

from pages.home import section, stat_card  # noqa: F401  (re-exported for the other pages)


def fit_fig(fig, height=340, left=70, bottom=70, legend_top=False):
    """Even sizes and fixed margins, so axis labels show even if the chart is drawn in a hidden tab."""
    fig.update_layout(height=height, margin=dict(l=left, r=25, t=55, b=bottom),
                      title_x=0, title_font_size=15)
    if legend_top:
        # legend sits between the title and the plot, so give the top more room
        fig.update_layout(legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None),
                          margin=dict(l=left, r=25, t=85, b=bottom))
    fig.update_xaxes(automargin=True, title_standoff=10)
    fig.update_yaxes(automargin=True, title_standoff=10)
    return fig


def chart(fig=None, notes=(), graph_id=None):
    """A chart in an outlined card with a short note under it on what it shows and why it's here."""
    graph = dcc.Graph(id=graph_id, config={"displayModeBar": False}) if graph_id else \
        dcc.Graph(figure=fig, config={"displayModeBar": False})
    return html.Div([graph, html.Ul([html.Li(n) for n in notes], className="chart-note") if notes else None],
                    className="chart-block h-100")


def table_block(title, table, note=None):
    """A table in an outlined card, matching the chart cards."""
    return html.Div([
        html.Div(title, className="sub-label"),
        table,
        html.Small(note, className="text-muted") if note else None,
    ], className="chart-block h-100")


def findings(items, per_row=2, title="Key findings"):
    """Findings as equal boxes in a grid (2 or 3 per row)."""
    return html.Div([
        html.Div(title, className="funnel-label mt-2"),
        dbc.Row([dbc.Col(html.P(t, className="caveat mb-0"), md=12 // per_row) for t in items], className="g-3"),
    ])


def step_title(step, text):
    return [html.Span(step, className="step-badge"), text]


def nice_table(df):
    return dbc.Table.from_dataframe(df, bordered=False, hover=True, size="sm", responsive=True, className="mb-1")
