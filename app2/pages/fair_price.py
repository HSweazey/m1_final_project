#Import libraries
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np

from price_models import test, MODEL_NAMES, DEFAULT_MODEL, predict

#Shows the models never saw: the test set (artists not in the training data)
shows = test.copy().sort_values(["name", "start_local"]).reset_index(drop=True)
shows["listings"] = np.exp(shows["log_listings_vs_venue"] + shows["log_venue_listings"]).round().astype(int)

#Page layout
layout = dbc.Container([

    html.H2("Fair Price Estimator", className="mt-4"),

    html.P(
        "Estimate a show's typical resale price with the model picked at the "
        "top of the page. The shows here are from the test set: their artists "
        "were never seen by the models, so this is a fair check."
    ),

    html.Hr(),

    html.Label("Select a Concert"),

    dcc.Dropdown(
        id="fair-concert",
        options=[
            {
                "label": f"{row['name']} — {row['venue']}, {row['city']}, {row['state']} ({str(row['start_local'])[:10]})",
                "value": i
            }
            for i, row in shows.iterrows()
        ],
        value=0,
        clearable=False,
        style={"color": "black"}
    ),

    html.Br(),

    html.Label("Number of Ticket Listings"),

    dbc.Input(
        id="fair-listings",
        type="number",
        min=1,
        value=int(shows.loc[0, "listings"])
    ),
    html.Small(
        "Changing the listings changes how this show's supply compares with "
        "the venue's usual (log_listings_vs_venue).",
        className="text-muted"
    ),

    html.Br(),
    html.Br(),

    html.Div(id="fair-price-output"),

    html.Hr(),

    html.Small(
        "Predictions are typical (median-like) prices, since every model "
        "predicts log price. Estimated prices are not guaranteed market values."
    )

], fluid=True)


#Update listings when concert changes
@callback(
    Output("fair-listings", "value"),
    Input("fair-concert", "value")
)
def update_inputs(concert):
    return int(shows.loc[concert, "listings"])


#Generate predicted price
@callback(
    Output("fair-price-output", "children"),
    Input("fair-concert", "value"),
    Input("fair-listings", "value"),
    Input("model-picker", "value")
)
def predict_price(concert, listings, model_name):

    if concert is None or listings is None or listings < 1:
        return dbc.Alert("Please enter valid values.", color="warning")

    row = shows.loc[[concert]].copy()
    row["log_listings_vs_venue"] = np.log(listings) - row["log_venue_listings"]

    predicted_price = float(predict(model_name, row)[0])
    actual_price = float(row["price_median"].iloc[0])

    # Every model on the same show, for comparison
    others = pd.DataFrame({
        "Model": MODEL_NAMES,
        "Estimated Price ($)": [round(float(predict(m, row)[0]), 2) for m in MODEL_NAMES],
    })
    others["Model"] = [f"{m} (selected)" if m == model_name else m for m in MODEL_NAMES]

    return html.Div([
        dbc.Row([

            dbc.Col(dbc.Card(dbc.CardBody([
                html.H5(f"Estimated Ticket Price ({model_name})"),
                html.H2(f"${predicted_price:,.2f}")
            ])), md=6),

            dbc.Col(dbc.Card(dbc.CardBody([
                html.H5("Actual Median Resale Price"),
                html.H2(f"${actual_price:,.2f}")
            ])), md=6)

        ], className="mb-3"),

        html.H5("All models on this show"),
        dbc.Table.from_dataframe(others, striped=True, bordered=True, hover=True),
    ])
