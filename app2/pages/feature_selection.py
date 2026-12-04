
# Import libraries
import pandas as pd
import plotly.express as px
from dash import html, dcc
import dash_bootstrap_components as dbc

# Recommended features from notebook 08
features = pd.DataFrame({

    "Feature": [
        "sg_venue_score",
        "log_venue_listings",
        "log_listings_vs_venue",
        "log_listeners",
        "log_plays_per_listener",
        "genre",
        "is_vegas",
        "log_median_income",
        "weekday",
        "time_of_day",
        "sg_unmatched"
    ],

    "Description": [
        "Venue popularity",
        "Typical venue listings",
        "Show listings relative to venue",
        "Artist popularity",
        "Fan engagement",
        "Music genre",
        "Las Vegas location",
        "Local household income",
        "Day of the week",
        "Show start time",
        "Unmatched SeatGeek venue"
    ]

})

# Cross-validation results from notebook 08
results = pd.DataFrame({

    "Model": [
        "Baseline",
        "Forward Selection",
        "Recommended Features",
        "All Candidates"
    ],

    "RMSE": [
        0.614,
        0.547,
        0.542,
        0.541
    ]

})

# Graph: Compare feature selection results
fig = px.bar(
    results,
    x="Model",
    y="RMSE",
    color="Model",
    text="RMSE",
    title="Cross-Validation RMSE Comparison",
    template="plotly_dark"
)

fig.update_traces(textposition="outside")
fig.update_layout(showlegend=False)
fig.update_yaxes(range=[0, 0.7], title="RMSE (Log Price)")

# Feature selection page layout
layout = dbc.Container([

    html.H2("Feature Selection", className="mt-4"),

    html.P(
        "Feature selection identifies important predictors "
        "while reducing unnecessary model complexity."
    ),

    # Summary cards
    dbc.Row([

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Candidate Features"),
            html.H2("18")
        ])), md=3),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Recommended Features"),
            html.H2("11")
        ])), md=3),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("CV RMSE (Log Price)"),
            html.H2("0.542")
        ])), md=3),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("CV R-Squared"),
            html.H2("0.22")
        ])), md=3)

    ], className="mb-4"),

    # Model comparison
    dcc.Graph(figure=fig),

    html.Hr(),

    # Feature selection methods
    html.H3("Feature Selection Methods"),

    dbc.Accordion([

        dbc.AccordionItem(
            "VIF was used to identify multicollinearity "
            "between predictors.",
            title="Variance Inflation Factor (VIF)"
        ),

        dbc.AccordionItem(
            "Forward selection adds predictors that improve "
            "cross-validation performance.",
            title="Forward Selection"
        ),

        dbc.AccordionItem(
            "Backward selection removes less useful predictors "
            "from the full model.",
            title="Backward Selection"
        ),

        dbc.AccordionItem(
            "RFECV recursively removes features using "
            "cross-validation to evaluate performance.",
            title="Recursive Feature Elimination"
        ),

        dbc.AccordionItem(
            "Lasso uses an L1 penalty to shrink coefficients "
            "and identify important predictors. At the selected "
            "alpha of 0.0002, it retained 38 of 40 encoded columns.",
            title="Lasso Feature Selection"
        )

    ], start_collapsed=True),

    html.Hr(),

    # Recommended features
    html.H3("Recommended Predictors"),

    dbc.Table.from_dataframe(
        features,
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    ),

    html.Hr(),

    # Findings
    html.H3("Key Findings"),

    html.Ul([
        html.Li(
            "Venue popularity was the strongest individual predictor."
        ),
        html.Li(
            "Artist popularity and fan engagement were important "
            "pricing predictors."
        ),
        html.Li(
            "The recommended feature set performed similarly "
            "to the full candidate feature set."
        ),
        html.Li(
            "The recommended linear model explained approximately "
            "22% of the variation in log ticket prices."
        )
    ]),

    html.P(
        "Source: 08_feature_selection(1).ipynb. "
        "Results are from training-set cross-validation, "
        "not final test-set evaluation.",
        className="text-muted"
    )

], fluid=True)

# Regularized regression feature selection results
regularized_features = pd.DataFrame({
    "Model": ["Ridge", "Lasso", "Elastic Net"],
    "Features Kept": [493, 466, 489],
    "Features Removed": [0, 27, 4],
    "Percentage Kept": [100.0, 94.5, 99.2]
})

# Graph: Compare features retained by each model
reg_feature_fig = px.bar(
    regularized_features,
    x="Model",
    y=["Features Kept", "Features Removed"],
    barmode="stack",
    title="Feature Retention by Regularized Model",
    template="plotly_dark"
)

reg_feature_fig.update_layout(
    yaxis_title="Number of Encoded Features"
)

# Add regularized feature selection to page
layout.children.extend([

    html.Hr(),

    html.H3("Regularized Regression Feature Selection"),

    html.P(
        "Ridge, Lasso, and Elastic Net use penalties "
        "to shrink regression coefficients and reduce "
        "model complexity."
    ),

    # Summary cards
    dbc.Row([

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Total Encoded Features"),
            html.H2("493")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Retained by All Models"),
            html.H2("463")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Features Removed by Lasso"),
            html.H2("27")
        ])), md=4)

    ], className="mb-4"),

    # Feature retention graph
    dcc.Graph(figure=reg_feature_fig),

    # Feature retention table
    dbc.Table.from_dataframe(
        regularized_features,
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    ),

    html.H4("Key Findings"),

    html.Ul([
        html.Li(
            "Ridge retained all 493 encoded features."
        ),
        html.Li(
            "Lasso removed 27 encoded features."
        ),
        html.Li(
            "Elastic Net removed 4 encoded features."
        ),
        html.Li(
            "All three models retained 463 common encoded features."
        ),
        html.Li(
            "Music tags and state had high total coefficient "
            "magnitudes across their encoded categories."
        )
    ]),

    html.P(
        "Categorical variables with many levels can have larger "
        "combined coefficient magnitudes. These values should "
        "not be interpreted as individual predictor effects."
    ),

    html.P(
        "Source: 10_enet.ipynb. These results use daily ticket "
        "prices and a different feature set from the previous "
        "feature selection analysis. The original notebook "
        "also reported a convergence warning.",
        className="text-muted"
    )

])