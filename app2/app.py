
#Import libraries
from pages import fair_price
from pages import over_underpriced
from pages import model_performance
from pages import home
<<<<<<< HEAD
# from pages import explore
=======
>>>>>>> a37cdbea3d8a6b8706d32472e627a649b31ec206
from pages import feature_selection
from pages import when_to_buy
from pages import explore
from pages import simulation
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc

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

    dbc.Tabs([
        dbc.Tab(home.layout, label="Home"),
<<<<<<< HEAD
        # dbc.Tab(explore.layout, label="Explore Data"),
=======
        dbc.Tab(explore.layout, label="Explore Data"),
        dbc.Tab(simulation.layout, label="Simulation"),
>>>>>>> a37cdbea3d8a6b8706d32472e627a649b31ec206
        dbc.Tab(feature_selection.layout, label="Feature Selection"),
        dbc.Tab(model_performance.layout, label="Model Performance"),
        dbc.Tab(fair_price.layout, label="Fair Price Estimator"),
        dbc.Tab(when_to_buy.layout, label="When to Buy"),
        dbc.Tab(over_underpriced.layout, label="Over/Underpriced Shows"),
        dbc.Tab(label="PCA & Clustering")
])

], fluid=True)

#Run the application
if __name__ == "__main__":
    app.run(debug=True, port=8051)


#hi
