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

    # Actual vs. predicted prices section
    html.Section([

        html.H3(
            "Actual vs. Predicted Prices",
            className="hp-section-title"
        ),

        html.Div([

            dcc.Graph(id="ou-scatter"),

            html.P(
                "Points above the reference line have actual "
                "prices higher than predicted. Points below "
                "the line have prices lower than predicted.",
                className="chart-note"
            )

        ], className="chart-block")

    ], className="hp-section hp-sec-1 mb-4"),

       # Interactive filters and ranking table
    html.Section([

        html.H3(
            "Explore Concert Price Differences",
            className="hp-section-title"
        ),

        dbc.Row([

            dbc.Col([

                html.Label(
                    "Price Category",
                    className="input-label"
                ),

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

                html.Label(
                    "Number of Concerts",
                    className="input-label"
                ),

                dcc.Dropdown(
                    id="number-shows",
                    options=[10, 20, 50, 100],
                    value=10,
                    clearable=False,
                    style={"color": "black"}
                )

            ], md=6)

        ], className="g-3 mb-4"),

        html.Div(
            id="price-ranking-table",
            className="scroll-table"
        ),

        html.P(
            "This table ranks concerts by the percentage difference "
            "between actual and predicted ticket prices.",
            className="chart-note"
        ),

        html.Small(
            "Source: held-out test predictions. "
            "Overpriced and underpriced are relative "
            "to model estimates.",
            className="text-muted"
        )

    ], className="hp-section hp-sec-2 mb-4"),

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

# Price difference summary section
layout.children.extend([

    html.Section([

        html.H3(
            "Price Difference Summary",
            className="hp-section-title"
        ),

        html.P(
            "Explore overall pricing differences across "
            "all held-out test concerts."
        ),

        html.Div(id="ou-summary-cards"),

        html.P(
            "These summary cards show how frequently actual "
            "ticket prices differ from model predictions "
            "and the average magnitude of those differences.",
            className="chart-note mt-3"
        )

    ], className="hp-section hp-sec-3 mb-4")

])

# Update price difference summary cards
@callback(
    Output("ou-summary-cards", "children"),
    Input("model-picker", "value")
)
def update_summary_cards(model_name):

    df = with_differences(model_name)

    total = len(df)

    overpriced = (df["price_difference"] > 0).sum()

    underpriced = (df["price_difference"] < 0).sum()

    avg_difference = df["price_difference"].abs().mean()

    summaries = [
        ("Total Concerts", f"{total:,}"),
        ("Overpriced Concerts", f"{overpriced:,}"),
        ("Underpriced Concerts", f"{underpriced:,}"),
        ("Average Absolute Price Difference", f"${avg_difference:,.2f}")
    ]

    return dbc.Row([

        dbc.Col(

            html.Div([

                html.Div(label, className="tile-label"),

                html.Div(value, className="tile-value")

            ], className=f"stat-tile tile-{i + 1}"),

            md=3

        )

        for i, (label, value) in enumerate(summaries)

    ], className="g-3")

# Top concert price differences section
layout.children.extend([

    html.Section([

        html.H3(
            "Top Concert Price Differences",
            className="hp-section-title"
        ),

        html.P(
            "Visualize the concerts with the largest "
            "price differences based on the selected category."
        ),

        html.Div([

            dcc.Graph(id="ou-top-concerts"),

            html.P(
                "Positive percentages indicate concerts priced above "
                "model predictions, while negative percentages indicate "
                "concerts priced below model predictions.",
                className="chart-note"
            )

        ], className="chart-block mb-3"),

        html.Small(
            "This chart uses the price category and number "
            "of concerts selected above.",
            className="text-muted"
        )

    ], className="hp-section hp-sec-4 mb-4")

])

# Update top concert price differences
@callback(
    Output("ou-top-concerts", "figure"),
    Input("price-category", "value"),
    Input("number-shows", "value"),
    Input("model-picker", "value")
)
def update_top_concerts(category, number, model_name):

    df = with_differences(model_name)

    if category == "Overpriced":
        result = df[df["price_difference"] > 0].sort_values(
            "percent_difference", ascending=False
        )
    else:
        result = df[df["price_difference"] < 0].sort_values(
            "percent_difference", ascending=True
        )

    result = result.head(number).copy()

    result["Concert"] = (
        result["name"] + " | " + result["city"]
    )

    fig = px.bar(
        result,
        x="percent_difference",
        y="Concert",
        orientation="h",
        hover_data=[
            "venue",
            "actual_price",
            "predicted_price",
            "price_difference"
        ],
        title=f"Top {category} Concerts ({model_name})",
        template=PLOT_TEMPLATE
    )

    fig.update_layout(
        xaxis_title="Price Difference (%)",
        yaxis_title="Concert",
        height=max(400, len(result) * 30 + 100),
        yaxis=dict(autorange="reversed")
    )

    return fig