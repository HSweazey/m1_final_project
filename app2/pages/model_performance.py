#Import libraries
from dash import html, dcc
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px

#Linear regression results
ols = pd.DataFrame({
    "Model": ["Time only", "+ Artist", "+ Venue", "+ Supply"],
    "CV RMSE": [0.725, 0.710, 0.655, 0.643],
    "Test RMSE": [0.779, 0.722, 0.679, 0.670],
    "CV R²": [0.016, 0.051, 0.195, 0.224],
    "Test R²": [0.018, 0.158, 0.254, 0.274]
})

#RMSE visualization
rmse_fig = px.bar(
    ols,
    x="Model",
    y=["CV RMSE", "Test RMSE"],
    barmode="group",
    title="Linear Regression: RMSE",
    template="plotly_dark"
)

rmse_fig.add_hline(
    y=0.787,
    line_dash="dash",
    annotation_text="Baseline RMSE"
)

#R-squared visualization
r2_fig = px.bar(
    ols,
    x="Model",
    y=["CV R²", "Test R²"],
    barmode="group",
    title="Linear Regression: R²",
    template="plotly_dark"
)

#Page layout
layout = dbc.Container([

    html.H2("Model Performance", className="mt-4"),

    html.P(
        "Evaluating predictive models for concert "
        "ticket resale prices."
    ),

    html.Hr(),

    html.H3("Linear Regression (OLS)"),

    html.P(
        "The model predicts log median ticket prices "
        "using time, artist, venue, and supply features."
    ),

    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("0.670"),
            html.P("Test RMSE (log price)")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("0.274"),
            html.P("Test R²")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("5,844"),
            html.P("Test Observations")
        ])), md=4)
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dcc.Graph(figure=rmse_fig), md=6),
        dbc.Col(dcc.Graph(figure=r2_fig), md=6)
    ]),

    dbc.Table.from_dataframe(
        ols,
        striped=True,
        bordered=True,
        hover=True
    ),

    html.P(
        "Adding artist, venue, and supply information "
        "improved predictive performance."
    ),

    html.Small("Source: linear.ipynb"),

    html.Hr(),

    html.H3("Regularized Regression"),

    html.P(
        "Ridge, Lasso, and Elastic Net results are "
        "evaluated separately because their notebook "
        "uses a different prediction target and dataset."
    ),

    html.Hr(),

    html.H3("Additional Models"),

    dbc.Alert(
        "KNN, Regression Tree, and Random Forest "
        "results are pending.",
        color="secondary"
    )

], fluid=True)

#Regularized regression results
regularized = pd.DataFrame({
    "Model": ["Ridge", "Lasso", "Elastic Net"],
    "Alpha": [0.001, 0.001, 0.001],
    "CV RMSE ($)": [322.7504, 322.7439, 322.6306],
    "Test RMSE ($)": [225.4648, 225.6716, 225.4399],
    "Test R²": [0.1030, 0.1014, 0.1032],
    "Features Kept (%)": [100.0, 94.5, 99.2]
})

#RMSE visualization
reg_rmse_fig = px.bar(
    regularized,
    x="Model",
    y=["CV RMSE ($)", "Test RMSE ($)"],
    barmode="group",
    title="Regularized Regression: RMSE",
    template="plotly_dark"
)

#R-squared visualization
reg_r2_fig = px.bar(
    regularized,
    x="Model",
    y="Test R²",
    color="Model",
    title="Regularized Regression: Test R²",
    template="plotly_dark"
)

#Feature retention visualization
retention_fig = px.bar(
    regularized,
    x="Model",
    y="Features Kept (%)",
    color="Model",
    title="Feature Retention by Model",
    template="plotly_dark"
)

#Regularization strength
alpha_results = pd.DataFrame({
    "Alpha": ["0", "0.001", "0.1", "1"],
    "Ridge": [322.7672, 322.7504, 325.4203, 327.4436],
    "Lasso": [322.7672, 322.7439, 323.1386, 324.7875],
    "Elastic Net": [322.7672, 322.6306, 324.9477, 326.9227]
})

#Regularization visualization
alpha_fig = px.line(
    alpha_results,
    x="Alpha",
    y=["Ridge", "Lasso", "Elastic Net"],
    markers=True,
    title="RMSE by Regularization Strength",
    template="plotly_dark"
)

alpha_fig.update_layout(
    yaxis_title="CV RMSE ($)",
    xaxis_title="Alpha"
)

#Add regularized results to the page
layout.children.extend([

    html.Hr(),

    html.H3("Ridge, Lasso, and Elastic Net Results"),

    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("Elastic Net"),
            html.P("Best Regularized Model by CV RMSE")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("$225.44"),
            html.P("Test RMSE")
        ])), md=4),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.H3("0.1032"),
            html.P("Test R²")
        ])), md=4)
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dcc.Graph(figure=reg_rmse_fig), md=6),
        dbc.Col(dcc.Graph(figure=reg_r2_fig), md=6)
    ]),

    dbc.Table.from_dataframe(
        regularized.round(4),
        striped=True,
        bordered=True,
        hover=True,
        responsive=True
    ),

    dbc.Row([
        dbc.Col(dcc.Graph(figure=alpha_fig), md=6),
        dbc.Col(dcc.Graph(figure=retention_fig), md=6)
    ]),

    html.H4("Key Findings"),

    html.Ul([
        html.Li(
            "Elastic Net achieved the lowest cross-validation RMSE."
        ),
        html.Li(
            "All three models selected an alpha of 0.001."
        ),
        html.Li(
            "Lasso retained the fewest encoded features."
        ),
        html.Li(
            "The three models had similar predictive performance."
        )
    ]),

    dbc.Alert(
        "These models predict daily median ticket prices in dollars. "
        "Their results are not directly comparable to the OLS "
        "model's log-price results. The original notebook also "
        "reported a convergence warning.",
        color="secondary"
    ),

    html.Small("Source: 10_enet.ipynb")

])