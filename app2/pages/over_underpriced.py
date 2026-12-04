
#Import libraries
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from pathlib import Path

#Load predictions
MODEL_DIR = Path(__file__).resolve().parents[1] / "models"

df = pd.read_csv(MODEL_DIR / "ols_predictions.csv")

#Actual versus predicted prices
fig = px.scatter(
    df,
    x="predicted_price",
    y="actual_price",
    hover_name="name",
    hover_data=["city", "state", "percent_difference"],
    title="Actual vs. Predicted Ticket Prices",
    template="plotly_dark",
    opacity=0.5
)

#Reference line
maximum = max(
    df["actual_price"].max(),
    df["predicted_price"].max()
)

fig.add_shape(
    type="line",
    x0=0,
    y0=0,
    x1=maximum,
    y1=maximum,
    line=dict(color="white", dash="dash")
)

fig.update_layout(
    xaxis_title="Predicted Price ($)",
    yaxis_title="Actual Price ($)"
)

#Page layout
layout = dbc.Container([

    html.H2("Over/Underpriced Shows", className="mt-4"),

    html.P(
        "Compare historical ticket prices with "
        "prices predicted by our OLS model."
    ),

    html.Hr(),

    dcc.Graph(figure=fig),

    html.P(
        "Points above the reference line have actual "
        "prices higher than predicted. Points below "
        "the line have prices lower than predicted."
    ),

    html.Hr(),

    html.H3("Explore Concert Price Differences"),

    dbc.Row([

        dbc.Col([

            html.Label("Price Category"),

            dcc.Dropdown(
                id="price-category",
                options=[
                    "Overpriced",
                    "Underpriced"
                ],
                value="Overpriced",
                clearable=False,
                style={"color": "black"}
            )

        ], md=6),

        dbc.Col([

            html.Label("Number of Concerts"),

            dcc.Dropdown(
                id="number-shows",
                options=[10, 20, 50, 100],
                value=10,
                clearable=False,
                style={"color": "black"}
            )

        ], md=6)

    ]),

    html.Br(),

    html.Div(id="price-ranking-table"),

    html.Small(
        "Source: Held-out OLS test predictions. "
        "Overpriced and underpriced are relative "
        "to model estimates."
    )

], fluid=True)


#Interactive ranking table
@callback(
    Output("price-ranking-table", "children"),
    Input("price-category", "value"),
    Input("number-shows", "value")
)
def update_table(category, number):

    if category == "Overpriced":

        result = df[df["price_difference"] > 0]

        result = result.sort_values(
            "percent_difference",
            ascending=False
        )

    else:

        result = df[df["price_difference"] < 0]

        result = result.sort_values(
            "percent_difference",
            ascending=True
        )

    result = result.head(number)

    result = result[[
        "name",
        "city",
        "state",
        "actual_price",
        "predicted_price",
        "price_difference",
        "percent_difference"
    ]].copy()

    result.columns = [
        "Concert",
        "City",
        "State",
        "Actual Price ($)",
        "Predicted Price ($)",
        "Difference ($)",
        "Difference (%)"
    ]

    result = result.round(2)

    return dbc.Table.from_dataframe(
        result,
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    )
