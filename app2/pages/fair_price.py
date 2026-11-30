
#Import libraries
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
import joblib
from pathlib import Path

#Load model and data
MODEL_DIR = Path(__file__).resolve().parents[1] / "models"

model = joblib.load(MODEL_DIR / "ols_model.joblib")
features = joblib.load(MODEL_DIR / "ols_features.joblib")
df = pd.read_csv(MODEL_DIR / "ols_predictions.csv")

#Page layout
layout = dbc.Container([

    html.H2("Fair Price Estimator", className="mt-4"),

    html.P(
        "Estimate concert ticket resale prices using "
        "our trained linear regression model."
    ),

    html.Hr(),

    html.Label("Select a Concert"),

    dcc.Dropdown(
        id="fair-concert",
        options=[
            {
                "label": f"{row['name']} — {row['city']}, {row['state']}",
                "value": i
            }
            for i, row in df.iterrows()
        ],
        value=0,
        clearable=False,
        style={"color": "black"}
    ),

    html.Br(),

    html.Label("Days Until Concert"),

    dcc.Slider(
        id="fair-days",
        min=int(df["days_to_show"].min()),
        max=int(df["days_to_show"].max()),
        step=1,
        value=int(df.iloc[0]["days_to_show"]),
        tooltip={"always_visible": True}
    ),

    html.Br(),

    html.Label("Number of Ticket Listings"),

    dbc.Input(
        id="fair-listings",
        type="number",
        min=1,
        value=int(df.iloc[0]["listings"])
    ),

    html.Br(),

    html.Div(id="fair-price-output"),

    html.Hr(),

    html.Small(
        "Predictions are based on the OLS model. "
        "Estimated prices are not guaranteed market values."
    )

], fluid=True)


#Update inputs when concert changes
@callback(
    Output("fair-days", "value"),
    Output("fair-listings", "value"),
    Input("fair-concert", "value")
)
def update_inputs(concert):

    row = df.loc[concert]

    return int(row["days_to_show"]), int(row["listings"])


#Generate predicted price
@callback(
    Output("fair-price-output", "children"),
    Input("fair-concert", "value"),
    Input("fair-days", "value"),
    Input("fair-listings", "value")
)
def predict_price(concert, days, listings):

    if concert is None or days is None or listings is None or listings < 1:
        return dbc.Alert("Please enter valid values.", color="warning")

    row = df.loc[[concert], features].copy()

    #Match categorical data types used during model training
    row["is_weekend"] = row["is_weekend"].astype(str)
    row["on_tour"] = row["on_tour"].astype(str)

    row["days_to_show"] = days

    #Preserve the notebook's existing log transformation
    original_listings = df.loc[concert, "listings"]
    original_log = df.loc[concert, "log_listings"]

    if listings != original_listings:
        if np.isclose(original_log, np.log1p(original_listings)):
            row["log_listings"] = np.log1p(listings)
        elif original_listings > 0 and np.isclose(original_log, np.log(original_listings)):
            row["log_listings"] = np.log(listings)
        else:
            return dbc.Alert(
                "Unable to verify the listings transformation.",
                color="warning"
            )

    predicted_price = float(np.exp(model.predict(row)[0]))

    actual_price = df.loc[concert, "actual_price"]

    return dbc.Row([

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Estimated Ticket Price"),
            html.H2(f"${predicted_price:,.2f}")
        ])), md=6),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Historical Actual Price"),
            html.H2(f"${actual_price:,.2f}")
        ])), md=6)

    ])
