#Import libraries
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE, INK
import plotly.express as px

from price_models import TEST_PREDICTIONS

#Page layout
layout = dbc.Container([

    html.H2("Over/Underpriced Shows", className="mt-4"),

    html.P(
        "Compare actual resale prices of the test shows (artists the models "
        "never saw) with the price predicted by the model picked at the top "
        "of the page."
    ),

    html.Hr(),

    dcc.Graph(id="ou-scatter"),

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
        "Source: held-out test predictions. "
        "Overpriced and underpriced are relative "
        "to model estimates."
    )

], fluid=True)


def with_differences(model_name):
    df = TEST_PREDICTIONS.rename(columns={"price_median": "actual_price"})
    df["predicted_price"] = df[model_name]
    df["price_difference"] = df["actual_price"] - df["predicted_price"]
    df["percent_difference"] = 100 * df["price_difference"] / df["predicted_price"]
    return df


#Actual versus predicted prices
@callback(
    Output("ou-scatter", "figure"),
    Input("model-picker", "value")
)
def update_scatter(model_name):
    df = with_differences(model_name)
    fig = px.scatter(
        df,
        x="predicted_price",
        y="actual_price",
        hover_name="name",
        hover_data=["venue", "city", "state", "percent_difference"],
        title=f"Actual vs. Predicted Ticket Prices ({model_name}, test shows)",
        template=PLOT_TEMPLATE,
        opacity=0.5,
        log_x=True,
        log_y=True
    )
    low = min(df["actual_price"].min(), df["predicted_price"].min())
    high = max(df["actual_price"].max(), df["predicted_price"].max())
    fig.add_shape(type="line", x0=low, y0=low, x1=high, y1=high,
                  line=dict(color=INK, dash="dash"))
    fig.update_layout(xaxis_title="Predicted Price ($, log scale)",
                      yaxis_title="Actual Price ($, log scale)")
    return fig


#Interactive ranking table
@callback(
    Output("price-ranking-table", "children"),
    Input("price-category", "value"),
    Input("number-shows", "value"),
    Input("model-picker", "value")
)
def update_table(category, number, model_name):

    df = with_differences(model_name)

    if category == "Overpriced":
        result = df[df["price_difference"] > 0].sort_values("percent_difference", ascending=False)
    else:
        result = df[df["price_difference"] < 0].sort_values("percent_difference", ascending=True)

    result = result.head(number)[[
        "name",
        "venue",
        "city",
        "state",
        "actual_price",
        "predicted_price",
        "price_difference",
        "percent_difference"
    ]].copy()

    result.columns = [
        "Concert",
        "Venue",
        "City",
        "State",
        "Actual Price ($)",
        "Predicted Price ($)",
        "Difference ($)",
        "Difference (%)"
    ]

    return dbc.Table.from_dataframe(
        result.round(2),
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    )
