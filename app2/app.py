
#Import libraries
from pages import over_underpriced
from pages import model_performance
from pages import home
from pages import explore
from pages import feature_selection
from pages import when_to_buy
from pages import clustering
from pages import explore
from pages import simulation
from dash import Dash, html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from price_models import MODEL_NAMES, DEFAULT_MODEL, MODEL_NOTES, SCORES

#Initialize the application
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

server = app.server

#Dashboard layout
app.layout = dbc.Container([

    # Header: title on the left, model picker on the right
    html.Div([
        dbc.Row([
            dbc.Col([
                html.H1("Pricing the Pit", className="app-title mb-1"),
                html.P("Modeling what drives concert resale prices across 13,373 US shows",
                       className="app-subtitle mb-1"),
                html.Small(
                    "Target: log median resale price about 14 days before the show · "
                    "Jul–Nov 2026 · artist-grouped 80/20 train/test split",
                    className="app-meta"
                ),
            ], lg=6),

            # Model picker: used by Simulation and Over/Underpriced
            dbc.Col([
                html.Label("Price model", className="picker-label"),
                dcc.Dropdown(
                    id="model-picker",
                    options=[
                        {"label": f"{name} (best, default)" if name == DEFAULT_MODEL else name,
                         "value": name}
                        for name in MODEL_NAMES
                    ],
                    value=DEFAULT_MODEL,
                    clearable=False,
                    persistence=True,
                    style={"color": "black"},
                ),
                html.Small(id="model-picker-note", className="picker-note"),
            ], lg=6),
        ], className="g-3 align-items-center"),
    ], className="app-header"),

    # tab_id + active_tab: the first tab's content is shown on load
    # (without it, some browsers, e.g. the VS Code preview, show nothing until a tab is clicked)
    dbc.Tabs([
        dbc.Tab(home.layout, label="Home", tab_id="home"),
        dbc.Tab(simulation.layout, label="Simulation", tab_id="simulation"),
        dbc.Tab(explore.layout, label="Explore Data", tab_id="explore"),
        dbc.Tab(feature_selection.layout, label="Feature Selection", tab_id="feature-selection"),
        dbc.Tab(model_performance.layout, label="Model Performance", tab_id="model-performance"),
        dbc.Tab(over_underpriced.layout, label="Over/Underpriced Shows", tab_id="over-underpriced"),
        dbc.Tab(clustering.layout, label="Concert Clustering", tab_id="clustering"),
    ], id="tabs", active_tab="home", className="app-tabs"),

], fluid=True, className="app-shell")


# Charts drawn while their tab is hidden lose their axis labels (Plotly can't measure them).
# Firing a window resize when a tab opens makes Plotly redraw them at full size.
app.clientside_callback(
    """
    function(tab) {
        setTimeout(function() { window.dispatchEvent(new Event('resize')); }, 60);
        return window.dash_clientside.no_update;
    }
    """,
    Output("tabs", "className"),
    Input("tabs", "active_tab"),
)


@callback(Output("model-picker-note", "children"), Input("model-picker", "value"))
def describe_model(name):
    r2 = SCORES.set_index("Model").loc[name, "Test R²"]
    return f"{MODEL_NOTES[name]}. Test R² {r2:.3f}. Used on the Simulation and Over/Underpriced tabs."


#Run the application
if __name__ == "__main__":
    app.run(debug=True, port=8051)
