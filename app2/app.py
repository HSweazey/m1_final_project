
#Import libraries
from pages import fair_price
from pages import over_underpriced
from pages import model_performance
from pages import home
from pages import feature_selection
from pages import when_to_buy
from pages import explore
from pages import simulation
from dash import Dash, html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from price_models import MODEL_NAMES, DEFAULT_MODEL, MODEL_NOTES, SCORES

#Initialize the application
app = Dash(__name__, external_stylesheets=[dbc.themes.DARKLY])
server = app.server

#Dashboard layout
app.layout = dbc.Container([

    html.H1("Ticket Market Insights", className="text-center mt-4"),

    html.H4(
        "Concert Ticket Resale Analytics",
        className="text-center text-muted"
    ),

    html.Hr(),

    html.P(
        "Exploring concert ticket prices through predictive models",
        className="text-center"
    ),

    # Model picker: used by Simulation, Fair Price Estimator and Over/Underpriced
    dbc.Row([
        dbc.Col(html.Label("Price model", className="fw-bold mt-1"), width="auto"),
        dbc.Col(dcc.Dropdown(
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
        ), md=4),
        dbc.Col(html.Small(id="model-picker-note", className="text-muted"), md=5),
    ], justify="center", className="mb-3 g-2 align-items-center"),

    dbc.Tabs([
        dbc.Tab(home.layout, label="Home"),
        dbc.Tab(explore.layout, label="Explore Data"),
        dbc.Tab(simulation.layout, label="Simulation"),
        dbc.Tab(feature_selection.layout, label="Feature Selection"),
        dbc.Tab(model_performance.layout, label="Model Performance"),
        dbc.Tab(fair_price.layout, label="Fair Price Estimator"),
        dbc.Tab(when_to_buy.layout, label="When to Buy"),
        dbc.Tab(over_underpriced.layout, label="Over/Underpriced Shows"),
        dbc.Tab(label="PCA & Clustering")
])

], fluid=True)

@callback(Output("model-picker-note", "children"), Input("model-picker", "value"))
def describe_model(name):
    r2 = SCORES.set_index("Model").loc[name, "Test R²"]
    return f"{MODEL_NOTES[name]}. Test R² {r2:.3f}. Used on the Simulation, Fair Price and Over/Underpriced tabs."


#Run the application
if __name__ == "__main__":
    app.run(debug=True, port=8051)
