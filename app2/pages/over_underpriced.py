#Import libraries
from dash import html, dcc, callback, Input, Output
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE, INK, COLORS
import plotly.express as px
from components import section, stat_card, fit_fig, chart, step_title

from price_models import TEST_PREDICTIONS

#Page layout
layout = dbc.Container([

    # Summary tiles (follow the model picker)
    html.Div(id="ou-summary-cards", className="mt-1"),

    html.Div([
        html.Div("What this is", className="part-tag"),
        html.Div([
            html.H3("Which past shows sold for more or less than the model expected?", className="part-title"),
            html.P("These are the test shows: real past concerts whose artists the models never saw. "
                   "\"Overpriced\" means the show resold for more than the model predicted, \"underpriced\" "
                   "means less. It's relative to the model, not a judgment of the price.", className="mb-0"),
        ]),
    ], className="part-banner"),

    # All shows at once
    dbc.Row(dbc.Col(section(step_title("1", "See Every Test Show"), "sec-1", [
        dbc.Row([
            dbc.Col(chart(graph_id="ou-scatter", notes=[
                "Each dot is one test show: predicted price across, actual price up (both on log scales).",
                "Dots above the dashed line sold for more than predicted (overpriced), below it for less "
                "(underpriced).",
            ]), lg=7),
            dbc.Col(html.Div([
                html.Div("How to read it", className="sub-label"),
                html.P("A perfect model would put every dot on the dashed line.", className="caveat note-box mb-2"),
                html.P("The cloud is flatter than the line: cheap shows are predicted too high and the most "
                       "expensive ones too low, so the biggest misses are the priciest shows.",
                       className="caveat note-box mb-2"),
                html.P("Switch the model at the top of the page to see how each one spreads the shows.",
                       className="caveat note-box mb-0"),
            ], className="chart-block h-100"), lg=5),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # The biggest misses
    dbc.Row(dbc.Col(section(step_title("2", "Find the Biggest Gaps"), "sec-2", [
        html.P("Pick a direction and how many shows to list. The chart and the table show the same shows, "
               "ranked by the percentage gap between actual and predicted price."),
        dbc.Row([
            dbc.Col([
                html.Label("Price category", className="input-label"),
                dcc.Dropdown(id="price-category", options=["Overpriced", "Underpriced"], value="Overpriced",
                             clearable=False, style={"color": "black"}),
            ], md=6),
            dbc.Col([
                html.Label("Number of concerts", className="input-label"),
                dcc.Dropdown(id="number-shows", options=[10, 20, 50, 100], value=10,
                             clearable=False, style={"color": "black"}),
            ], md=6),
        ], className="g-3 mb-3"),
        chart(graph_id="ou-top-concerts", notes=[
            "The shows with the largest gaps for the chosen direction and model.",
            "Overpriced gaps can be several hundred percent (a few very expensive shows); underpriced gaps can't "
            "go below -100%.",
        ]),
        html.Div([
            html.Div("The same shows in detail", className="sub-label"),
            html.Div(id="price-ranking-table", className="scroll-table"),
            html.Small("Source: held-out test predictions. Overpriced and underpriced are relative to model "
                       "estimates.", className="text-muted"),
        ], className="mt-3"),
    ])), className="g-3 mt-1"),

], fluid=True, className="hp-page")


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
        opacity=0.45,
        log_x=True,
        log_y=True,
        color_discrete_sequence=[COLORS[0]],
    )
    low = min(df["actual_price"].min(), df["predicted_price"].min())
    high = max(df["actual_price"].max(), df["predicted_price"].max())
    fig.add_shape(type="line", x0=low, y0=low, x1=high, y1=high,
                  line=dict(color=INK, dash="dash"))
    fig.update_layout(xaxis_title="Predicted price ($, log scale)",
                      yaxis_title="Actual price ($, log scale)",
                      title=f"Actual vs. predicted price ({model_name}, test shows)")
    ticks = [20, 50, 100, 200, 500, 1000]
    fig.update_xaxes(tickvals=ticks, ticktext=[f"${t:,}" for t in ticks])
    fig.update_yaxes(tickvals=ticks, ticktext=[f"${t:,}" for t in ticks])
    return fit_fig(fig, height=430)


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

    return dbc.Table.from_dataframe(result.round(2), bordered=False, hover=True, size="sm", className="mb-0")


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

    return dbc.Row([
        stat_card("Test concerts", f"{total:,}", f"scored by {model_name}", n=5),
        stat_card("Overpriced", f"{overpriced:,}", f"{overpriced / total:.0%} sold above the estimate", n=1),
        stat_card("Underpriced", f"{underpriced:,}", f"{underpriced / total:.0%} sold below the estimate", n=2),
        stat_card("Average gap", f"${avg_difference:,.2f}", "absolute, per show", n=4),
    ], className="g-3")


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
        title=f"Top {number} {category.lower()} concerts ({model_name})",
        template=PLOT_TEMPLATE,
        color_discrete_sequence=[COLORS[1] if category == "Overpriced" else COLORS[2]],
    )

    fig.update_layout(
        xaxis_title="Actual vs. predicted price (%)",
        yaxis_title=None,
        yaxis=dict(autorange="reversed")
    )

    return fit_fig(fig, height=max(380, len(result) * 26 + 120), left=260)