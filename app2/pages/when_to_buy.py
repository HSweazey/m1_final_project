
# Import libraries
from pathlib import Path
import pandas as pd
import plotly.express as px
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc

# Load historical pricing data
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

history = pd.read_parquet(
    DATA_DIR / "price_history.parquet",
    columns=[
        "daysToEvent",
        "medianPrice",
        "medianPriceBeforeFees",
        "listings",
        "eventId"
    ]
)

# Clean historical data
history["daysToEvent"] = pd.to_numeric(
    history["daysToEvent"], errors="coerce"
)

history = history[
    history["daysToEvent"].between(0, 90)
].copy()

history = history[history["listings"] >= 3]

# Remove invalid prices
for col in ["medianPrice", "medianPriceBeforeFees"]:
    history[col] = pd.to_numeric(
        history[col], errors="coerce"
    )
    history.loc[history[col] <= 0, col] = float("nan")

# Aggregate data before displaying graphs
daily = history.groupby("daysToEvent").agg(

    price_with_fees=("medianPrice", "median"),

    price_before_fees=("medianPriceBeforeFees", "median"),

    median_listings=("listings", "median"),

    concerts=("eventId", "nunique"),

    observations=("eventId", "size"),

    before_fee_count=("medianPriceBeforeFees", "count"),

    with_fee_count=("medianPrice", "count")

).reset_index()

# Free memory after aggregation
del history

# When to Buy page layout
layout = dbc.Container([

    html.H2("When to Buy Concert Tickets", className="mt-4"),

    html.P(
        "Explore historical ticket prices and listing availability "
        "as concerts approach."
    ),

    dbc.Row([

        dbc.Col([

            html.Label("Price Type"),

            dcc.Dropdown(
                id="history-price-type",
                options=[
                    {
                        "label": "Median Price Before Fees",
                        "value": "price_before_fees"
                    },
                    {
                        "label": "Median Price Including Fees",
                        "value": "price_with_fees"
                    }
                ],
                value="price_before_fees",
                clearable=False,
                style={"color": "black"}
            )

        ], md=6),

        dbc.Col([

            html.Label("Days Before Concert"),

            dcc.RangeSlider(
                id="history-days",
                min=0,
                max=90,
                step=1,
                value=[0, 90],
                marks={
                    0: "0",
                    15: "15",
                    30: "30",
                    45: "45",
                    60: "60",
                    75: "75",
                    90: "90"
                }
            )

        ], md=6)

    ], className="mb-4"),

    # Historical price trends
    dcc.Graph(id="historical-prices"),

    # Listing availability and coverage
    dbc.Row([
        dbc.Col(dcc.Graph(id="historical-listings"), md=6),
        dbc.Col(dcc.Graph(id="historical-coverage"), md=6)
    ]),

    html.Hr(),

    html.H3("Historical Price Summary"),

    html.Div(id="historical-summary"),

    html.P(
        "These trends describe historical asking prices, not "
        "guaranteed future prices. Different concerts may be "
        "represented at different days before an event.",
        className="text-muted"
    ),

    html.P(
        "Source: Gametime price_history.parquet. "
        "Restricted to 0-90 days before the event and "
        "observations with at least three listings.",
        className="text-muted"
    )

], fluid=True)


# Interactive callback
@callback(
    Output("historical-prices", "figure"),
    Output("historical-listings", "figure"),
    Output("historical-coverage", "figure"),
    Output("historical-summary", "children"),
    Input("history-price-type", "value"),
    Input("history-days", "value")
)
def update_history(price_type, days):

    filtered = daily[
        daily["daysToEvent"].between(days[0], days[1])
    ].copy()

    count_col = (
        "before_fee_count"
        if price_type == "price_before_fees"
        else "with_fee_count"
    )

    # Graph 1: Historical ticket prices
    fig1 = px.line(
        filtered,
        x="daysToEvent",
        y=price_type,
        markers=True,
        hover_data=[count_col],
        title="Historical Median Ticket Prices",
        labels={
            "daysToEvent": "Days Before Concert",
            price_type: "Median Ticket Price ($)"
        },
        template="plotly_dark"
    )

    fig1.update_xaxes(autorange="reversed")

    # Graph 2: Listing availability
    fig2 = px.line(
        filtered,
        x="daysToEvent",
        y="median_listings",
        title="Ticket Listing Availability",
        labels={
            "daysToEvent": "Days Before Concert",
            "median_listings": "Median Listings"
        },
        template="plotly_dark"
    )

    fig2.update_xaxes(autorange="reversed")

    # Graph 3: Number of concerts observed
    fig3 = px.bar(
        filtered,
        x="daysToEvent",
        y="concerts",
        title="Number of Concerts Observed",
        labels={
            "daysToEvent": "Days Before Concert",
            "concerts": "Concerts"
        },
        template="plotly_dark"
    )

    fig3.update_xaxes(autorange="reversed")

    # Identify lowest observed daily median
    valid = filtered[
        (filtered[count_col] >= 30)
        & filtered[price_type].notna()
    ]

    if valid.empty:

        summary = dbc.Alert(
            "Insufficient pricing observations in this range.",
            color="secondary"
        )

    else:

        lowest = valid.loc[valid[price_type].idxmin()]

        summary = dbc.Card(dbc.CardBody([

            html.H5("Lowest Observed Daily Median Price"),

            html.H2(f"${lowest[price_type]:,.2f}"),

            html.P(
                f"{int(lowest['daysToEvent'])} days before "
                "the concert."
            ),

            html.P(
                "Based on historical observations, "
                "not a guaranteed best time to buy."
            )

        ]))

    return fig1, fig2, fig3, summary
