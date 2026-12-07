
# Import libraries
import pandas as pd
import plotly.express as px
from dash import html, dcc
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE

# Recommended features from notebook 09
features = pd.DataFrame({

    "Feature": [
        "sg_venue_score",
        "log_venue_listings",
        "log_listeners",
        "genre",
        "time_of_day",
        "log_median_income",
        "is_vegas",
        "log_listings_vs_venue",
        "log_plays_per_listener",
        "log_sg_upcoming_events"
    ],

    "Description": [
        "Venue popularity (SeatGeek score)",
        "Typical venue listings (venue size)",
        "Artist popularity",
        "Music genre",
        "Show start time",
        "Local household income",
        "Las Vegas location",
        "Show listings relative to venue",
        "Fan engagement",
        "Venue's upcoming events"
    ]

})

# Cross-validation results from notebook 09
results = pd.DataFrame({

    "Model": [
        "Baseline",
        "Forward Selection",
        "Recommended Features",
        "All Candidates"
    ],

    "RMSE": [
        0.573,
        0.502,
        0.498,
        0.497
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
    template=PLOT_TEMPLATE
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

        dbc.Col(html.Div([
            html.Div("Candidate Features", className="tile-label"),
            html.Div("18", className="tile-value")
        ], className="stat-tile tile-1"), md=3),

        dbc.Col(html.Div([
            html.Div("Recommended Features", className="tile-label"),
            html.Div("10", className="tile-value")
        ], className="stat-tile tile-2"), md=3),

        dbc.Col(html.Div([
            html.Div("CV RMSE (Log Price)", className="tile-label"),
            html.Div("0.498", className="tile-value")
        ], className="stat-tile tile-3"), md=3),

        dbc.Col(html.Div([
            html.Div("CV R-Squared", className="tile-label"),
            html.Div("0.24", className="tile-value")
        ], className="stat-tile tile-4"), md=3)

    ], className="g-3 mt-1 mb-4"),

    # Model comparison
    html.Section([

        html.H3(
            "Cross-Validation Performance",
            className="hp-section-title"
        ),

        html.Div([
            dcc.Graph(figure=fig),

            html.P(
                "The 10 recommended features achieve nearly "
                "the same predictive performance as all 18 "
                "candidate features.",
                className="chart-note"
            )

        ], className="chart-block")

    ], className="hp-section hp-sec-2 mb-4"),

     # Feature selection methods
    html.Section([

        html.H3(
            "Feature Selection Methods",
            className="hp-section-title"
        ),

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
                "alpha of 0.0002, it retained 39 of 40 encoded columns, "
                "so we used how long each feature survived along the "
                "lasso path instead.",
                title="Lasso Feature Selection"
            )

        ], start_collapsed=True)

    ], className="hp-section hp-sec-3 mb-4"),

    # Recommended features
    html.Section([

        html.H3(
            "Recommended Predictors",
            className="hp-section-title"
        ),

        html.Div([
            dbc.Table.from_dataframe(
                features,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )
        ], className="scroll-table"),

        html.P(
            "These 10 predictors were selected to balance "
            "predictive performance and model complexity.",
            className="chart-note"
        )

    ], className="hp-section hp-sec-4 mb-4"),

    # Findings
    html.Section([

        html.H3(
            "Key Findings",
            className="hp-section-title"
        ),

        html.Ul([
            html.Li(
                "Venue popularity was the strongest individual predictor "
                "(it explains 17% of the variation in log price on its own)."
            ),
            html.Li(
                "Artist popularity and fan engagement were important "
                "pricing predictors."
            ),
            html.Li(
                "The recommended feature set performed almost the same "
                "as all 18 candidates (CV RMSE 0.498 vs. 0.497)."
            ),
            html.Li(
                "The recommended linear model explained approximately "
                "24% of the variation in log ticket prices."
            )
        ]),

        html.P(
            "Source: 09_feature_selection.ipynb. "
            "Results are from training-set cross-validation, "
            "not final test-set evaluation.",
            className="text-muted"
        )

    ], className="hp-section hp-sec-5 mb-4")

], fluid=True)

# Regularized regression feature selection results
regularized_features = pd.DataFrame({
    "Model": ["Ridge", "Lasso", "Elastic Net"],
    "Features Kept": [45, 35, 36],
    "Features Removed": [0, 10, 9],
    "Percentage Kept": [100.0, 77.8, 80.0]
})

# Graph: Compare features retained by each model
reg_feature_fig = px.bar(
    regularized_features,
    x="Model",
    y=["Features Kept", "Features Removed"],
    barmode="stack",
    title="Feature Retention by Regularized Model",
    template=PLOT_TEMPLATE
)

reg_feature_fig.update_layout(
    yaxis_title="Number of Encoded Features"
)

# Add regularized feature selection to page
layout.children.extend([

    html.Section([

        html.H3(
            "Regularized Regression Feature Selection",
            className="hp-section-title"
        ),

        html.P(
            "Ridge, Lasso, and Elastic Net use penalties "
            "to shrink regression coefficients and reduce "
            "model complexity."
        ),

        # Summary cards
        dbc.Row([

            dbc.Col(html.Div([
                html.Div("Total Encoded Features", className="tile-label"),
                html.Div("45", className="tile-value")
            ], className="stat-tile tile-1"), md=4),

            dbc.Col(html.Div([
                html.Div("Retained by All Models", className="tile-label"),
                html.Div("35", className="tile-value")
            ], className="stat-tile tile-2"), md=4),

            dbc.Col(html.Div([
                html.Div("Features Removed by Lasso", className="tile-label"),
                html.Div("10", className="tile-value")
            ], className="stat-tile tile-3"), md=4)

        ], className="g-3 mb-4"),

        # Feature retention graph
        html.Div([

            dcc.Graph(figure=reg_feature_fig),

            html.P(
                "Lasso removed the most encoded features, "
                "while Ridge retained all 45.",
                className="chart-note"
            )

        ], className="chart-block"),

        # Feature retention table
        html.Div([

            dbc.Table.from_dataframe(
                regularized_features,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table"),

        html.P(
            "The table compares the number and percentage "
            "of features retained by each regularized model.",
            className="chart-note"
        ),

        html.H4("Key Findings", className="sub-label mt-4"),

        html.Ul([
            html.Li(
                "Ridge retained all 45 encoded features."
            ),
            html.Li(
                "Lasso removed 10 encoded features."
            ),
            html.Li(
                "Elastic Net (l1_ratio 0.75) removed 9 encoded features."
            ),
            html.Li(
                "All the models retained the same 35 encoded features."
            ),
            html.Li(
                "All the models had almost the same CV RMSE "
                "(0.4963 to 0.4965), so the penalty type barely mattered."
            ),
            html.Li(
                "Genre had the largest coefficients: Latin and "
                "classical/soundtrack shows priced highest and "
                "metal/punk lowest."
            )
        ]),

        html.P(
            "Categorical variables with many levels can have larger "
            "combined coefficient magnitudes. These values should "
            "not be interpreted as individual predictor effects."
        ),

        html.P(
            "Source: 10A_enet_full.ipynb (all 18 candidate features, "
            "45 encoded columns). The app's lasso, ridge and elastic net "
            "price models use the settings from 10B_enet_selected.ipynb "
            "(the 10 recommended features).",
            className="text-muted"
        )

    ], className="hp-section hp-sec-1 mb-4")

])

# Full vs selected feature sets
feature_reduction = pd.DataFrame({
    "Feature Set": ["Full", "Selected"],
    "Predictors Retained": [18, 10],
    "Predictors Removed": [0, 8]
})

# Graph: Original predictor reduction
reduction_fig = px.bar(
    feature_reduction,
    x="Feature Set",
    y=["Predictors Retained", "Predictors Removed"],
    barmode="stack",
    title="Original Predictor Reduction",
    template=PLOT_TEMPLATE
)

reduction_fig.update_layout(
    yaxis_title="Number of Original Predictors",
    xaxis_title="Feature Set"
)

# Full vs. selected feature sets section
layout.children.extend([

    html.Section([

        html.H3(
            "Full vs. Selected Feature Sets",
            className="hp-section-title"
        ),

        html.P(
            "Compare the full and selected feature sets to understand "
            "the balance between model complexity and predictive performance."
        ),

        # Summary cards
        dbc.Row([

            dbc.Col(html.Div([
                html.Div("Full Predictors", className="tile-label"),
                html.Div("18", className="tile-value")
            ], className="stat-tile tile-1"), md=4),

            dbc.Col(html.Div([
                html.Div("Selected Predictors", className="tile-label"),
                html.Div("10", className="tile-value")
            ], className="stat-tile tile-2"), md=4),

            dbc.Col(html.Div([
                html.Div("Predictor Reduction", className="tile-label"),
                html.Div("44.4%", className="tile-value")
            ], className="stat-tile tile-3"), md=4)

        ], className="g-3 mb-4"),

        # Feature reduction graph
        html.Div([

            dcc.Graph(figure=reduction_fig),

            html.P(
                "Feature selection reduced the original predictors "
                "from 18 to 10, removing eight predictors.",
                className="chart-note"
            )

        ], className="chart-block")

    ], className="hp-section hp-sec-2 mb-4")

])

# Encoded feature retention comparison
feature_comparison = pd.DataFrame({
    "Feature Set": ["Full - Elastic Net", "Selected - Lasso"],
    "Original Predictors": [18, 10],
    "Total Encoded Features": [45, 24],
    "Features Kept": [36, 20],
    "Features Removed": [9, 4],
    "CV RMSE": [0.4963, 0.4975],
    "Test RMSE": [0.4900, 0.4922]
})

# Graph: Encoded features retained and removed
retention_fig = px.bar(
    feature_comparison,
    x="Feature Set",
    y=["Features Kept", "Features Removed"],
    barmode="stack",
    title="Encoded Feature Retention: Full vs. Selected",
    template=PLOT_TEMPLATE
)

retention_fig.update_layout(
    yaxis_title="Number of Encoded Features",
    xaxis_title="Feature Set"
)

# Graph: Full vs. selected predictive performance
performance_comparison_fig = px.bar(
    feature_comparison,
    x="Feature Set",
    y=["CV RMSE", "Test RMSE"],
    barmode="group",
    title="Predictive Performance: Full vs. Selected",
    template=PLOT_TEMPLATE
)

performance_comparison_fig.update_layout(
    yaxis_title="RMSE (Log Price)",
    xaxis_title="Feature Set"
)

# Display full vs. selected comparison graphs
layout.children.extend([

    html.Section([

        html.H3(
            "Feature Retention and Model Performance",
            className="hp-section-title"
        ),

        dbc.Row([

            dbc.Col(html.Div([

                dcc.Graph(figure=retention_fig),

                html.P(
                    "The selected feature set retains fewer "
                    "encoded features than the full feature set.",
                    className="chart-note"
                )

            ], className="chart-block h-100"), md=6),

            dbc.Col(html.Div([

                dcc.Graph(figure=performance_comparison_fig),

                html.P(
                    "Both feature sets achieve similar predictive "
                    "performance despite their differences in complexity.",
                    className="chart-note"
                )

            ], className="chart-block h-100"), md=6)

        ], className="g-3")

    ], className="hp-section hp-sec-3 mb-4")

])

# Full vs. selected feature comparison table
layout.children.extend([

    html.H4("Feature Set Comparison"),

    dbc.Table.from_dataframe(
        feature_comparison,
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    ),

    html.P(
        "Lower RMSE indicates better predictive performance. "
        "The selected feature set uses fewer predictors.",
        className="text-muted"
    ),

])

# Encoded features removed by the best models
removed_features_comparison = pd.DataFrame({
    "Full - Elastic Net": [
        "on_tour",
        "genre_country",
        "genre_pop",
        "genre_unknown",
        "weekday_Friday",
        "weekday_Monday",
        "weekday_Wednesday",
        "time_of_day_early",
        "month_10"
    ],
    "Selected - Lasso": [
        "genre_country",
        "genre_pop",
        "genre_unknown",
        "time_of_day_early",
        "",
        "",
        "",
        "",
        ""
    ]
})

# Display removed features
layout.children.extend([

    html.Section([

        html.H3(
            "Encoded Features Removed",
            className="hp-section-title"
        ),

        html.P(
            "These encoded features had coefficients "
            "shrunk to exactly zero."
        ),

        html.Div([

            dbc.Table.from_dataframe(
                removed_features_comparison,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table"),

        html.P(
            "Elastic Net removed nine encoded features "
            "from the full feature set, while Lasso removed "
            "four from the selected feature set.",
            className="chart-note"
        )

    ], className="hp-section hp-sec-5 mb-4")

])

# Full vs. selected feature set findings
layout.children.extend([

    html.Section([

        html.H3(
            "Key Findings: Full vs. Selected Features",
            className="hp-section-title"
        ),

        html.Ul([

            html.Li(
                "Feature selection reduced the original "
                "predictors from 18 to 10, a reduction of 44.4%."
            ),

            html.Li(
                "Regularization further reduces model complexity "
                "by shrinking some coefficients to zero."
            ),

            html.Li(
                "Comparing cross-validation and test RMSE helps "
                "evaluate the trade-off between model complexity "
                "and predictive performance."
            ),

            html.Li(
                "Original predictors and encoded features "
                "represent different levels of feature reduction."
            )

        ]),

        html.P(
            "Sources: 10A_enet_full.ipynb and "
            "10B_enet_selected.ipynb.",
            className="text-muted"
        )

    ], className="hp-section hp-sec-1 mb-4")

])