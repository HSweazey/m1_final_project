#Import libraries
from dash import html, dcc
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE
import plotly.express as px

from price_models import SCORES, DEFAULT_MODEL, MODEL_NOTES, train, test, FEATURES

#Scores are computed when the app starts, from the same data and settings as
#the notebooks (see price_models.py), so they always match the models in use.
scores = SCORES.copy()
models_only = scores[scores["Model"] != scores["Model"].iloc[0]]
best = scores.set_index("Model").loc[DEFAULT_MODEL]
ols = scores.set_index("Model").loc["Linear (OLS)"]
linear_family = models_only[models_only["Model"] != DEFAULT_MODEL]

table = scores.copy()
table.insert(1, "What it is", table["Model"].map(MODEL_NOTES).fillna("Predicts the training average for every show"))
table = table.round({"CV RMSE (log)": 4, "Test RMSE (log)": 4, "Test R²": 3, "Test MAE ($)": 2})

#RMSE visualization
rmse_fig = px.bar(
    models_only,
    x="Model",
    y=["CV RMSE (log)", "Test RMSE (log)"],
    barmode="group",
    title="RMSE on log price (lower is better)",
    template=PLOT_TEMPLATE
)
rmse_fig.add_hline(
    y=scores["Test RMSE (log)"].iloc[0],
    line_dash="dash",
    annotation_text="Baseline (test)"
)
rmse_fig.update_yaxes(range=[0.4, None])

#R-squared visualization
r2_fig = px.bar(
    models_only,
    x="Model",
    y="Test R²",
    color="Model",
    title="Test R² (higher is better)",
    template=PLOT_TEMPLATE
)
r2_fig.update_layout(showlegend=False)

#Page layout
layout = dbc.Container([

    html.H2("Model Performance", className="mt-4"),

    html.P(
        "Five models predict log median resale price from the same 10 "
        f"features, on the same split: {len(train):,} training shows and "
        f"{len(test):,} test shows, split by artist so no test artist is in "
        "the training data. Each model was tuned with the same 5 "
        "artist-grouped CV folds, then scored once on the test shows."
    ),

    html.Hr(),

    html.H3(f"Best model: {DEFAULT_MODEL}"),

    # Summary cards
    dbc.Row([

        dbc.Col(html.Div([
            html.Div("Test RMSE (Log Price)", className="tile-label"),
            html.Div(f"{best['Test RMSE (log)']:.3f}", className="tile-value"),
            html.Div(f"OLS: {ols['Test RMSE (log)']:.3f}", className="tile-note")
        ], className="stat-tile tile-1"), md=3),

        dbc.Col(html.Div([
            html.Div("Test R²", className="tile-label"),
            html.Div(f"{best['Test R²']:.3f}", className="tile-value"),
            html.Div(f"OLS: {ols['Test R²']:.3f}", className="tile-note")
        ], className="stat-tile tile-2"), md=3),

        dbc.Col(html.Div([
            html.Div("Test MAE", className="tile-label"),
            html.Div(f"${best['Test MAE ($)']:.2f}", className="tile-value"),
            html.Div(f"OLS: ${ols['Test MAE ($)']:.2f}", className="tile-note")
        ], className="stat-tile tile-3"), md=3),

        dbc.Col(html.Div([
            html.Div("Test Shows", className="tile-label"),
            html.Div(f"{len(test):,}", className="tile-value")
        ], className="stat-tile tile-4"), md=3)

    ], className="g-3 mt-1 mb-4"),

    html.P(
        f"KNN regression achieved the best test performance, "
        f"with an average absolute prediction error of "
        f"${best['Test MAE ($)']:.2f}.",
        className="text-muted"
    ),

    # Model performance graphs
    html.Section([

        html.H3(
            "Model Performance Comparison",
            className="hp-section-title"
        ),

        dbc.Row([

            dbc.Col(html.Div([

                dcc.Graph(figure=rmse_fig),

                html.P(
                    "KNN regression achieved the lowest test RMSE, "
                    "indicating better predictive performance.",
                    className="chart-note"
                )

            ], className="chart-block h-100"), md=6),

            dbc.Col(html.Div([

                dcc.Graph(figure=r2_fig),

                html.P(
                    f"KNN regression explains {best['Test R²']:.1%} "
                    "of the variation in log ticket prices.",
                    className="chart-note"
                )

            ], className="chart-block h-100"), md=6)

        ], className="g-3")

    ], className="hp-section hp-sec-2 mb-4"),

     # Model comparison table
    html.Section([

        html.H3(
            "Model Comparison Table",
            className="hp-section-title"
        ),

        html.Div([

            dbc.Table.from_dataframe(
                table,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table"),

        html.P(
            "All five prediction models outperform the baseline, "
            "with KNN achieving the best overall performance.",
            className="chart-note"
        )

    ], className="hp-section hp-sec-3 mb-4"),

     # Key findings section
    html.Section([

        html.H3(
            "Key Findings",
            className="hp-section-title"
        ),

        html.Ul([
            html.Li(
                f"KNN regression is the best price model: test R² {best['Test R²']:.3f} "
                f"vs {ols['Test R²']:.3f} for OLS. It can use combinations of features "
                "(for example a popular artist at a small, high-scoring venue), while "
                "the linear models add up one fixed effect per feature."
            ),
            html.Li(
                f"The gain is real but small in dollars: MAE ${best['Test MAE ($)']:.0f} "
                f"vs ${ols['Test MAE ($)']:.0f} per show."
            ),
            html.Li(
                "Lasso, ridge and elastic net land on top of OLS (test R² "
                f"{linear_family['Test R²'].min():.3f} to {linear_family['Test R²'].max():.3f}). "
                "With about 10,700 training shows and only 10 features the linear model "
                "isn't overfitting, so the best penalty is tiny: regularization doesn't "
                "help here."
            ),
            html.Li(
                "Every model squeezes prices toward the middle: cheap shows are "
                "predicted too high and the most expensive ones too low."
            ),
            html.Li(
                "Predictions are typical (median-like) prices, because every model "
                "predicts log price."
            ),
        ]),

        html.Small(
            "Sources: 10B_enet_selected.ipynb, 11_linear.ipynb, 12_knn.ipynb. "
            f"Features: {', '.join(FEATURES)}."
        ),

    ], className="hp-section hp-sec-4 mb-4"),
    
    # Other models section
    html.Section([

        html.H3(
            "Other Models (Not Price Predictions)",
            className="hp-section-title"
        ),

    html.Ul([
        html.Li(
            "KNN genre classification (13_knn_genre): guesses a show's genre "
            "from its other traits and price. Right 29% of the time on test "
            "artists vs 19% for always guessing the most common genre, so genre "
            "can't be read off the other features, which is why it stays in the "
            "price models."
        ),
        html.Li(
            "K-means show types (14_kmeans_show_types): two types of shows, big "
            "venues with popular artists (median $141) and smaller venues with "
            "less popular artists (median $95). The type alone explains about "
            "14% of log price, even though price wasn't used to make the groups."
        ),
        ]),

    ], className="hp-section hp-sec-5 mb-4"),

], fluid=True)

# Dollar prediction error comparison
dollar_error_fig = px.bar(
    scores,
    x="Model",
    y="Test MAE ($)",
    color="Model",
    title="Dollar Prediction Error by Model",
    template=PLOT_TEMPLATE
)

dollar_error_fig.update_layout(
    yaxis_title="Mean Absolute Error ($)",
    xaxis_title="Model",
    showlegend=False
)

# Display dollar prediction error
layout.children.extend([

    html.Section([

        html.H3(
            "Dollar Prediction Error",
            className="hp-section-title"
        ),

        html.P(
            "Mean absolute error (MAE) measures how far "
            "predicted ticket prices are from actual prices "
            "on average, in dollars."
        ),

        html.Div([

            dcc.Graph(figure=dollar_error_fig),

            html.P(
                f"KNN regression has the lowest mean absolute "
                f"error of ${best['Test MAE ($)']:.2f} per concert.",
                className="chart-note"
            )

        ], className="chart-block")

    ], className="hp-section hp-sec-1 mb-4")

])

# Import pandas for the configuration table
import pandas as pd

# KNN model configuration
knn_config = pd.DataFrame({
    "Setting": [
        "Distance Method",
        "Number of Neighbors (K)",
        "Selected Predictors",
        "Numeric Feature Weight",
        "Categorical and Binary Weight",
        "Training Shows",
        "Testing Shows"
    ],
    "Value": [
        "Weighted Gower",
        "25",
        str(len(FEATURES)),
        "1.0",
        "0.1",
        f"{len(train):,}",
        f"{len(test):,}"
    ]
})

# Display KNN configuration
layout.children.extend([

    html.Section([

        html.H3(
            "K-Nearest Neighbors (KNN)",
            className="hp-section-title"
        ),

        html.P(
            "KNN estimates ticket prices using similar "
            "historical concerts."
        ),

        html.H4(
            "Final Model Configuration",
            className="sub-label"
        ),

        html.Div([

            dbc.Table.from_dataframe(
                knn_config,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table"),

        html.P(
            "The final KNN model uses weighted Gower distance "
            "and 25 nearest neighbors across 10 selected predictors.",
            className="chart-note"
        )

    ], className="hp-section hp-sec-2 mb-4")

])

# KNN distance method comparison
knn_results = pd.DataFrame({
    "Method": [
        "Standardized", "Standardized",
        "Gower", "Gower",
        "Weighted Gower", "Weighted Gower"
    ],
    "Feature Set": [
        "Selected (10)", "Full (18)",
        "Selected (10)", "Full (18)",
        "Selected (10)", "Full (18)"
    ],
    "Best K": [51, 51, 51, 51, 25, 25],
    "CV RMSE": [
        0.5048, 0.5170,
        0.5008, 0.5129,
        0.4852, 0.4860
    ],
    "CV R²": [
        0.2174, 0.1790,
        0.2292, 0.1928,
        0.2770, 0.2742
    ]
})

# Distance method visualization
knn_cv_fig = px.bar(
    knn_results,
    x="Method",
    y="CV RMSE",
    color="Feature Set",
    barmode="group",
    title="KNN Distance Methods: CV RMSE",
    template=PLOT_TEMPLATE,
    hover_data=["Best K", "CV R²"]
)

knn_cv_fig.add_hline(
    y=0.4979,
    line_dash="dash",
    annotation_text="OLS Reference"
)

knn_cv_fig.update_layout(
    yaxis_title="CV RMSE (Log Price)",
    xaxis_title="Distance Method"
)

# Display KNN distance method comparison
layout.children.extend([

    html.Section([

        html.H3(
            "Distance Method Comparison",
            className="hp-section-title"
        ),

        html.P(
            "Three distance methods were evaluated using "
            "both the full and selected feature sets."
        ),

        html.Div([

            dcc.Graph(figure=knn_cv_fig),

            html.P(
                "Lower CV RMSE indicates better predictive "
                "performance during cross-validation.",
                className="chart-note"
            )

        ], className="chart-block mb-3"),

        html.Div([

            dbc.Table.from_dataframe(
                knn_results.round(4),
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table")

    ], className="hp-section hp-sec-3 mb-4")

])

# KNN key findings
layout.children.extend([

    html.Section([

        html.H3(
            "Key Findings: KNN",
            className="hp-section-title"
        ),

        html.Ul([

            html.Li(
                "Weighted Gower achieved better cross-validation "
                "performance than standardized and equal-weight Gower."
            ),

            html.Li(
                "The selected 10 predictors performed slightly "
                "better than the full 18 predictors."
            ),

            html.Li(
                "The final KNN model uses 25 neighbors and "
                "reduces categorical and binary feature weights to 0.1."
            ),

            html.Li(
                "KNN captures nonlinear relationships between "
                "concert characteristics and ticket prices."
            )

        ]),

        html.Small(
            "Sources: 12_knn.ipynb and price_models.py."
        )

    ], className="hp-section hp-sec-4 mb-4")

])