# Import libraries
import pandas as pd
import plotly.express as px
from dash import html
import dash_bootstrap_components as dbc
from theme import PLOT_TEMPLATE, COLORS
from components import section, stat_card, fit_fig, chart, table_block, findings, step_title, nice_table

# Recommended features from notebook 09
features = pd.DataFrame({
    "Feature": [
        "sg_venue_score", "log_venue_listings", "log_listeners", "genre", "time_of_day",
        "log_median_income", "is_vegas", "log_listings_vs_venue", "log_plays_per_listener",
        "log_sg_upcoming_events", "log_artist_shows",
    ],
    "Description": [
        "Venue popularity (SeatGeek score)", "Typical venue listings (venue size)", "Artist popularity",
        "Music genre", "Show start time", "Local household income", "Las Vegas location",
        "Show listings relative to venue", "Fan engagement", "Venue's upcoming events",
        "Artist's number of shows (tour size)",
    ],
})

# Cross-validation results from notebook 09
results = pd.DataFrame({
    "Model": ["Baseline", "Forward Selection", "Recommended Features", "All Candidates"],
    "RMSE": [0.573, 0.502, 0.498, 0.497],
})

# Graph: Compare feature selection results
fig = px.bar(results, x="Model", y="RMSE", color="Model", text="RMSE",
             title="Cross-validation RMSE by feature set", template=PLOT_TEMPLATE)
fig.update_traces(textposition="outside")
fig.update_layout(showlegend=False, xaxis_title=None)
fig.update_yaxes(range=[0, 0.7], title="RMSE (log price)")
fit_fig(fig)

# Regularized regression feature selection results (10A, all 18 candidates)
regularized_features = pd.DataFrame({
    "Model": ["Ridge", "Lasso", "Elastic Net"],
    "Features Kept": [45, 35, 36],
    "Features Removed": [0, 10, 9],
    "Percentage Kept": [100.0, 77.8, 80.0],
})

reg_feature_fig = px.bar(regularized_features, x="Model", y=["Features Kept", "Features Removed"],
                         barmode="stack", title="Encoded columns kept by each penalty", template=PLOT_TEMPLATE,
                         color_discrete_sequence=[COLORS[2], COLORS[1]])
reg_feature_fig.update_layout(yaxis_title="Encoded columns", xaxis_title=None)
fit_fig(reg_feature_fig, legend_top=True)

# Full vs selected feature sets
feature_reduction = pd.DataFrame({
    "Feature Set": ["Full", "Selected"],
    "Predictors Retained": [18, 11],
    "Predictors Removed": [0, 7],
})

reduction_fig = px.bar(feature_reduction, x="Feature Set", y=["Predictors Retained", "Predictors Removed"],
                       barmode="stack", title="Original predictors: full vs. selected", template=PLOT_TEMPLATE,
                       color_discrete_sequence=[COLORS[2], COLORS[1]])
reduction_fig.update_layout(yaxis_title="Original predictors", xaxis_title=None)
fit_fig(reduction_fig, legend_top=True)

# Encoded feature retention comparison
feature_comparison = pd.DataFrame({
    "Feature Set": ["Full - Elastic Net", "Selected - Elastic Net"],
    "Original Predictors": [18, 11],
    "Total Encoded Features": [45, 25],
    "Features Kept": [36, 21],
    "Features Removed": [9, 4],
    "CV RMSE": [0.4963, 0.4973],
    "Test RMSE": [0.4900, 0.4927],
})

retention_fig = px.bar(feature_comparison, x="Feature Set", y=["Features Kept", "Features Removed"],
                       barmode="stack", title="Encoded columns: full vs. selected", template=PLOT_TEMPLATE,
                       color_discrete_sequence=[COLORS[2], COLORS[1]])
retention_fig.update_layout(yaxis_title="Encoded columns", xaxis_title=None)
fit_fig(retention_fig, legend_top=True)

performance_comparison_fig = px.bar(feature_comparison, x="Feature Set", y=["CV RMSE", "Test RMSE"],
                                    barmode="group", title="Predictive performance: full vs. selected",
                                    template=PLOT_TEMPLATE, text_auto=".4f")
performance_comparison_fig.update_layout(yaxis_title="RMSE (log price)", xaxis_title=None)
performance_comparison_fig.update_yaxes(range=[0, 0.6])
fit_fig(performance_comparison_fig, legend_top=True)

# Encoded features removed by the best models
removed_features_comparison = pd.DataFrame({
    "Full - Elastic Net": ["on_tour", "genre_country", "genre_pop", "genre_unknown", "weekday_Friday",
                           "weekday_Monday", "weekday_Wednesday", "time_of_day_early", "month_10"],
    "Selected - Elastic Net": ["genre_country", "genre_pop", "genre_unknown", "time_of_day_early",
                         "", "", "", "", ""],
})

# Feature selection page layout
layout = dbc.Container([

    # Headline numbers
    dbc.Row([
        stat_card("Candidate features", "18", "built in 07 and 09", n=1),
        stat_card("Recommended features", "11", "used by every price model", n=2),
        stat_card("CV RMSE (log price)", "0.498", "vs. 0.497 with all 18", n=3),
        stat_card("CV R²", "0.24", "linear model, training CV", n=4),
    ], className="g-3 mt-1"),

    html.Div([
        html.Div("How we chose", className="part-tag"),
        html.Div([
            html.H3("From 18 candidate features to the 11 the models use", className="part-title"),
            html.P("Step 1 picks the 11 features in 09. Step 2 checks whether a penalty would drop even "
                   "more, and Step 3 compares the full and selected sets head to head.", className="mb-0"),
        ]),
    ], className="part-banner"),

    # Step 1
    dbc.Row(dbc.Col(section(step_title("1", "Pick the Features (09)"), "sec-1", [
        html.P("We ran five selection methods on the training data and kept the features most of them agreed on. "
               "Feature selection trades a little accuracy for a model that is simpler and easier to explain."),
        dbc.Row([
            dbc.Col(chart(fig, [
                "Cross-validated error for no features (baseline), forward selection, our 11 and all 18.",
                "The 11 recommended features do almost exactly as well as all 18, so the other 7 add little.",
            ]), lg=6),
            dbc.Col(table_block("The 11 recommended features", nice_table(features)), lg=6),
        ], className="g-3"),
        html.Div("The five selection methods", className="funnel-label mt-3"),
        dbc.Accordion([
            dbc.AccordionItem("VIF was used to identify multicollinearity between predictors.",
                              title="Variance Inflation Factor (VIF)"),
            dbc.AccordionItem("Forward selection adds predictors that improve cross-validation performance.",
                              title="Forward Selection"),
            dbc.AccordionItem("Backward selection removes less useful predictors from the full model.",
                              title="Backward Selection"),
            dbc.AccordionItem("RFECV recursively removes features using cross-validation to evaluate performance.",
                              title="Recursive Feature Elimination"),
            dbc.AccordionItem(
                "Lasso uses an L1 penalty to shrink coefficients and identify important predictors. At the "
                "selected alpha of 0.0002, it retained 39 of 40 encoded columns, so we used how long each "
                "feature survived along the lasso path instead.",
                title="Lasso Feature Selection"),
        ], start_collapsed=True),
        findings([
            "Venue popularity was the strongest individual predictor (it explains 17% of the variation in "
            "log price on its own).",
            "Artist popularity and fan engagement were important pricing predictors.",
            "The recommended feature set performed almost the same as all 18 candidates (CV RMSE 0.498 vs. 0.497).",
            "The recommended linear model explained approximately 24% of the variation in log ticket prices.",
        ]),
        html.Small("Source: 09_feature_selection.ipynb. Results are from training-set cross-validation, "
                   "not final test-set evaluation.", className="text-muted d-block mt-2"),
    ])), className="g-3 mt-1"),

    # Step 2
    dbc.Row(dbc.Col(section(step_title("2", "Let a Penalty Drop More (10A)"), "sec-2", [
        html.P("Ridge, lasso and elastic net shrink regression coefficients, and lasso and elastic net can "
               "shrink some to exactly zero. Here they run on all 18 candidates, which become 45 columns once "
               "genre, weekday and the other categories are one-hot encoded."),
        dbc.Row([
            stat_card("Total encoded columns", "45", "from 18 candidates", n=5),
            stat_card("Kept by every model", "35", "the shared core", n=3),
            stat_card("Dropped by lasso", "10", "set to exactly zero", n=1),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(chart(reg_feature_fig, [
                "How many of the 45 encoded columns each penalty keeps (teal) or drops (coral).",
                "Ridge never drops a column; lasso and elastic net drop about the same 10.",
            ]), lg=6),
            dbc.Col(table_block("Columns kept by each model", nice_table(regularized_features),
                                "Categorical variables with many levels can have larger combined coefficient "
                                "magnitudes. These values should not be read as individual predictor effects."),
                    lg=6),
        ], className="g-3"),
        findings([
            "Ridge retained all 45 encoded features.",
            "Lasso removed 10 encoded features.",
            "Elastic Net (l1_ratio 0.75) removed 9 encoded features.",
            "All the models retained the same 35 encoded features.",
            "All the models had almost the same CV RMSE (0.4963 to 0.4965), so the penalty type barely mattered.",
            "Genre had the largest coefficients: Latin and classical/soundtrack shows priced highest and "
            "metal/punk lowest.",
        ], per_row=3),
        html.Small("Source: 10A_enet_full.ipynb (all 18 candidate features, 45 encoded columns). The app's "
                   "lasso, ridge and elastic net price models use the settings from 10B_enet_selected.ipynb "
                   "(the 11 recommended features).", className="text-muted d-block mt-2"),
    ])), className="g-3 mt-1"),

    # Step 3
    dbc.Row(dbc.Col(section(step_title("3", "Compare Full vs. Selected Sets (10A vs. 10B)"), "sec-3", [
        html.P("The best penalized model on each set, side by side: the full 18 features with elastic net, "
               "and the selected 11 with elastic net (l1_ratio 0.75). The question is how much accuracy the "
               "smaller set gives up."),
        dbc.Row([
            stat_card("Full predictors", "18", "45 encoded columns", n=5),
            stat_card("Selected predictors", "11", "25 encoded columns", n=2),
            stat_card("Predictor reduction", "38.9%", "7 of 18 dropped", n=4),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(chart(reduction_fig, [
                "Selection in 09 drops 7 of the 18 original predictors before any model is fit.",
            ]), lg=6),
            dbc.Col(chart(retention_fig, [
                "After encoding, the penalty drops a few more columns on each set (coral).",
            ]), lg=6),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(chart(performance_comparison_fig, [
                "CV and test error for the two sets. Lower is better.",
                "The selected set is only 0.001 to 0.003 worse with about half the encoded columns (25 vs. 45).",
            ]), lg=6),
            dbc.Col(table_block("Encoded columns set to exactly zero",
                                nice_table(removed_features_comparison),
                                "Several weekday and month columns drop out of the full set, in line with 09 "
                                "leaving those features out."), lg=6),
        ], className="g-3"),
        html.Div(table_block("Feature set comparison", nice_table(feature_comparison),
                             "Lower RMSE indicates better predictive performance. The selected feature set "
                             "uses fewer predictors."), className="mt-3"),
        findings([
            "Feature selection reduced the original predictors from 18 to 11, a reduction of 38.9%.",
            "Regularization further reduces model complexity by shrinking some coefficients to zero.",
            "Comparing cross-validation and test RMSE helps evaluate the trade-off between model complexity "
            "and predictive performance.",
            "Original predictors and encoded features represent different levels of feature reduction.",
        ]),
        html.Small("Sources: 10A_enet_full.ipynb and 10B_enet_selected.ipynb.", className="text-muted d-block mt-2"),
    ])), className="g-3 mt-1"),

], fluid=True, className="hp-page")
