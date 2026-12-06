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

# Concert information section
layout.children.extend([

    html.Hr(),

    html.H3("Concert Information"),

    html.Div(id="fair-concert-info")

])

# Update concert information
@callback(
    Output("fair-concert-info", "children"),
    Input("fair-concert", "value")
)
def update_concert_info(concert):

    if concert is None:
        return dbc.Alert(
            "Please select a concert.",
            color="warning"
        )

    row = shows.loc[concert]

    concert_info = pd.DataFrame({
        "Concert Details": [
            "Artist",
            "Genre",
            "Venue",
            "Location",
            "Concert Date"
        ],
        "Information": [
            row["artist_name"],
            row["genre"],
            row["venue"],
            f"{row['city']}, {row['state']}",
            str(row["start_local"])[:10]
        ]
    })

    return dbc.Table.from_dataframe(
        concert_info,
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    )

# Estimated vs. actual price difference
layout.children.extend([

    html.Hr(),

    html.H3("Estimated vs. Actual Price"),

    html.P(
        "Compare the model's estimated ticket price "
        "with the recorded median resale price."
    ),

    html.Div(id="fair-price-difference"),

    html.Small(
        "Changing ticket listings creates a hypothetical "
        "estimate, while the actual price remains historical.",
        className="text-muted"
    )

])

# Calculate price difference
@callback(
    Output("fair-price-difference", "children"),
    Input("fair-concert", "value"),
    Input("fair-listings", "value"),
    Input("model-picker", "value")
)
def update_price_difference(concert, listings, model_name):

    if concert is None or listings is None or listings < 1:
        return dbc.Alert(
            "Please enter valid values.",
            color="warning"
        )

    row = shows.loc[[concert]].copy()

    row["log_listings_vs_venue"] = (
        np.log(listings) - row["log_venue_listings"]
    )

    predicted_price = float(predict(model_name, row)[0])
    actual_price = float(row["price_median"].iloc[0])

    difference = actual_price - predicted_price
    percent_difference = (difference / predicted_price) * 100

    return dbc.Row([

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Actual Minus Estimated Price"),
            html.H2(f"${difference:+,.2f}")
        ])), md=6),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Percentage Difference"),
            html.H2(f"{percent_difference:+.1f}%")
        ])), md=6)

    ], className="mb-3")

# Import visualization libraries
import plotly.express as px
from theme import PLOT_TEMPLATE

# Model price comparison section
layout.children.extend([

    html.Hr(),

    html.H3("Price Predictions Across Models"),

    html.P(
        "Compare estimated ticket prices across all five "
        "predictive models for the selected concert."
    ),

    dcc.Graph(id="fair-model-comparison"),

    html.Small(
        "The reference line represents the actual median "
        "resale price.",
        className="text-muted"
    )

])

# Update model price comparison chart
@callback(
    Output("fair-model-comparison", "figure"),
    Input("fair-concert", "value"),
    Input("fair-listings", "value"),
    Input("model-picker", "value")
)
def update_model_comparison(concert, listings, model_name):

    if concert is None or listings is None or listings < 1:
        return px.bar(
            title="Please enter valid values",
            template=PLOT_TEMPLATE
        )

    row = shows.loc[[concert]].copy()

    row["log_listings_vs_venue"] = (
        np.log(listings) - row["log_venue_listings"]
    )

    actual_price = float(row["price_median"].iloc[0])

    comparison = pd.DataFrame({
        "Model": MODEL_NAMES,
        "Estimated Price ($)": [
            float(predict(m, row)[0]) for m in MODEL_NAMES
        ],
        "Selection": [
            "Selected Model" if m == model_name else "Other Models"
            for m in MODEL_NAMES
        ]
    })

    fig = px.bar(
        comparison,
        x="Estimated Price ($)",
        y="Model",
        color="Selection",
        orientation="h",
        title="Estimated Ticket Prices by Model",
        template=PLOT_TEMPLATE
    )

    fig.add_vline(
        x=actual_price,
        line_dash="dash",
        annotation_text=f"Actual: ${actual_price:,.2f}"
    )

    return fig
