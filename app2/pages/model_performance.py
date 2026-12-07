#Import libraries
from dash import html, dcc
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE, COLORS, INK
import plotly.express as px
import pandas as pd
from components import section, stat_card, fit_fig, chart, table_block, findings, step_title, nice_table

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
    line_dash="dash", line_color=INK,
    annotation_text="Baseline (test)"
)
rmse_fig.update_yaxes(range=[0.4, None], title="RMSE (log price)")
rmse_fig.update_layout(xaxis_title=None)
fit_fig(rmse_fig, legend_top=True)

#R-squared visualization
r2_fig = px.bar(
    models_only,
    x="Model",
    y="Test R²",
    color="Model",
    title="Test R² (higher is better)",
    template=PLOT_TEMPLATE
)
r2_fig.update_layout(showlegend=False, xaxis_title=None)
r2_fig.update_traces(texttemplate="%{y:.3f}", textposition="outside")
r2_fig.update_yaxes(range=[0, 0.33])
fit_fig(r2_fig)


# Dollar prediction error comparison
dollar_error_fig = px.bar(scores, x="Model", y="Test MAE ($)", color="Model",
                          title="Dollar prediction error by model", template=PLOT_TEMPLATE)
dollar_error_fig.update_traces(texttemplate="$%{y:.2f}", textposition="outside")
dollar_error_fig.update_layout(yaxis_title="Mean absolute error ($)", xaxis_title=None, showlegend=False)
dollar_error_fig.update_yaxes(range=[0, scores["Test MAE ($)"].max() * 1.15])
fit_fig(dollar_error_fig)

# KNN model configuration
knn_config = pd.DataFrame({
    "Setting": ["Distance Method", "Number of Neighbors (K)", "Selected Predictors", "Numeric Feature Weight",
                "Categorical and Binary Weight", "Training Shows", "Testing Shows"],
    "Value": ["Weighted Gower", "25", str(len(FEATURES)), "1.0", "0.1", f"{len(train):,}", f"{len(test):,}"],
})

# KNN distance method comparison
knn_results = pd.DataFrame({
    "Method": ["Standardized", "Standardized", "Gower", "Gower", "Weighted Gower", "Weighted Gower"],
    "Feature Set": ["Selected (11)", "Full (18)"] * 3,
    "Best K": [51, 51, 51, 51, 25, 25],
    "CV RMSE": [0.5053, 0.5170, 0.5012, 0.5129, 0.4869, 0.4860],
    "CV R²": [0.2158, 0.1790, 0.2284, 0.1928, 0.2717, 0.2742],
})

knn_cv_fig = px.bar(knn_results, x="Method", y="CV RMSE", color="Feature Set", barmode="group",
                    title="KNN distance methods: CV RMSE", template=PLOT_TEMPLATE, hover_data=["Best K", "CV R²"])
knn_cv_fig.add_hline(y=0.4977, line_dash="dash", line_color=INK, annotation_text="OLS reference")
knn_cv_fig.update_layout(yaxis_title="CV RMSE (log price)", xaxis_title=None)
knn_cv_fig.update_yaxes(range=[0.45, 0.53])
fit_fig(knn_cv_fig, legend_top=True)

#Page layout
layout = dbc.Container([

    # Headline numbers for the best model
    dbc.Row([
        stat_card("Best model", DEFAULT_MODEL, "the app's default", n=5),
        stat_card("Test RMSE (log price)", f"{best['Test RMSE (log)']:.3f}", f"OLS {ols['Test RMSE (log)']:.3f}", n=2),
        stat_card("Test R²", f"{best['Test R²']:.3f}", f"OLS {ols['Test R²']:.3f}", n=3),
        stat_card("Test MAE per show", f"${best['Test MAE ($)']:.2f}", f"OLS ${ols['Test MAE ($)']:.2f}", n=4),
        stat_card("Test shows", f"{len(test):,}", "artists never seen in training", n=1),
    ], className="g-3 mt-1"),

    # How the models were compared
    dbc.Row(dbc.Col(section("How the Models Were Compared", "sec-1", [
        dbc.Row([
            dbc.Col(html.Div([html.Div("1", className="step-num"), html.Div(
                f"Same data: five models predict log median resale price from the same {len(FEATURES)} features.")],
                className="step"), md=4),
            dbc.Col(html.Div([html.Div("2", className="step-num"), html.Div(
                f"Same split: {len(train):,} training and {len(test):,} test shows, split by artist so no test "
                "artist is in the training data.")], className="step"), md=4),
            dbc.Col(html.Div([html.Div("3", className="step-num"), html.Div(
                "Same tuning: each model was tuned with the same 5 artist-grouped CV folds, then scored once "
                "on the test shows.")], className="step"), md=4),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # Price model comparison
    dbc.Row(dbc.Col(section("Price Model Comparison", "sec-2", [
        dbc.Row([
            dbc.Col(chart(rmse_fig, [
                "Cross-validated and test error on log price for each model. Lower is better; the dashed line "
                "is predicting the average for every show.",
                "CV and test agree closely, so no model is overfitting.",
            ]), lg=6),
            dbc.Col(chart(r2_fig, [
                "Share of the variation in log price each model explains on the test shows. Higher is better.",
                "KNN is clearly ahead; the four linear models are nearly tied.",
            ]), lg=6),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(chart(dollar_error_fig, [
                "Mean absolute error in dollars per test show: how far off a typical prediction is.",
                "The five price models are within about $2 of each other; all are about $8 to $10 better than the baseline.",
            ]), lg=6),
            dbc.Col(table_block("All scores", nice_table(table),
                                f"Features: {', '.join(FEATURES)}."), lg=6),
        ], className="g-3"),
        findings([
            f"KNN Regression is the best price model: test R² {best['Test R²']:.3f} vs {ols['Test R²']:.3f} for "
            "OLS. It can use combinations of features (for example a popular artist at a small, high-scoring "
            "venue), while the linear models add up one fixed effect per feature.",
            f"The gain is real but small in dollars: MAE ${best['Test MAE ($)']:.0f} vs ${ols['Test MAE ($)']:.0f} "
            "per show.",
            f"Lasso, ridge and elastic net land on top of OLS (test R² {linear_family['Test R²'].min():.3f} to "
            f"{linear_family['Test R²'].max():.3f}). With about 10,700 training shows and only 11 features the "
            "linear model isn't overfitting, so the best penalty is tiny: regularization doesn't help here.",
            "Every model squeezes prices toward the middle: cheap shows are predicted too high and the most "
            "expensive ones too low. Predictions are typical (median-like) prices, because every model "
            "predicts log price.",
        ]),
        html.Small("Sources: 10B_enet_selected.ipynb, 11_linear.ipynb, 12_knn.ipynb.",
                   className="text-muted d-block mt-2"),
    ])), className="g-3 mt-1"),

    # KNN details
    dbc.Row(dbc.Col(section("Inside the Best Model: KNN Regression", "sec-3", [
        html.P("KNN estimates a show's price from the 25 most similar shows in the training data. "
               "We tried three ways to measure \"similar\" on both feature sets."),
        dbc.Row([
            dbc.Col(chart(knn_cv_fig, [
                "Cross-validated error for each distance method on the selected 11 and full 18 features. "
                "The dashed line is OLS.",
                "Only weighted Gower beats OLS, and the selected 11 features do almost as well as all 18.",
            ]), lg=6),
            dbc.Col(table_block("Final model configuration", nice_table(knn_config),
                                "Weighted Gower counts each category or yes/no feature at 0.1 of a numeric one."),
                    lg=6),
        ], className="g-3 mb-3"),
        table_block("Distance method comparison", nice_table(knn_results.round(4)),
                    "Lower CV RMSE indicates better predictive performance during cross-validation."),
        findings([
            "Weighted Gower achieved better cross-validation performance than standardized and equal-weight Gower.",
            "The selected 11 predictors performed almost the same as the full 18 predictors (CV RMSE 0.487 vs. 0.486).",
            "The final KNN model uses 25 neighbors and reduces categorical and binary feature weights to 0.1.",
            "KNN captures nonlinear relationships between concert characteristics and ticket prices.",
        ]),
        html.Small("Sources: 12_knn.ipynb and price_models.py.", className="text-muted d-block mt-2"),
    ])), className="g-3 mt-1"),

    # Other models
    dbc.Row([
        dbc.Col(section("Other Model: KNN Genre Classification", "sec-4", [
            html.P("Guesses a show's genre from its other traits and price (13_knn_genre). Right 30% of the time "
                   "on test artists vs 19% for always guessing the most common genre, so genre can't be read off "
                   "the other features, which is why it stays in the price models.", className="mb-0"),
        ]), lg=6),
        dbc.Col(section("Other Model: K-means Show Types", "sec-5", [
            html.P("Two types of shows (14_kmeans_show_types): big venues with popular artists (median $140) and "
                   "smaller venues with less popular artists (median $95). The type alone explains about 13% of "
                   "log price, even though price wasn't used to make the groups. See the Concert Clustering tab.",
                   className="mb-0"),
        ]), lg=6),
    ], className="g-3 mt-1"),

], fluid=True, className="hp-page")
