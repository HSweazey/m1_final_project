#Import libraries
from dash import html
import dash_bootstrap_components as dbc

#Home page layout
layout = dbc.Container([

    #Project overview
    html.H2("Project Overview", className="mt-4"),

    html.P(
        "This project explores the concert ticket resale market "
        "using statistical analysis and predictive models to "
        "understand and predict ticket resale prices."
    ),

    html.Hr(),

    # Research questions
    html.H3("Research Questions"),

    html.Ol([
        html.Li("What drives the resale price of a concert ticket, how does it change as the show gets closer?"),
        html.Li("Which artist, venue and timing traits (popularity, genre, venue capacity, city, weekday, days until the show) best predict a show's resale price?")
    ]),

    html.Hr(),

    # Data sources
    html.H3("Data Sources"),

    dbc.Row([

        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H4("Gametime"),
                html.P("Daily ticket prices across shows and venues")
            ])),
            md=4
        ),

        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H4("SeatGeek"),
                html.P("Venue and event information")
            ])),
            md=4
        ),

        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H4("Last.fm"),
                html.P("Artist popularity")
            ])),
            md=4
        ),

        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H4("MusicBrainz"),
                html.P("Artist type and years")
            ])),
            md=4
        )

    ], className="mb-4"),

    html.Hr(),

    # Modeling methods
    html.H3("Modeling Methods"),

    dbc.Row([

        dbc.Col([
            html.H5("Supervised Learning"),
            html.Ul([
                html.Li("Linear Regression (OLS)"),
                html.Li("Ridge and Lasso Regression"),
                html.Li("Elastic Net"),
                html.Li("KNN Regression"),
                html.Li("Regression Tree"),
                html.Li("Random Forest")
            ])
        ], md=6),

        dbc.Col([
            html.H5("Unsupervised Learning"),
            html.Ul([
                html.Li("Principal Component Analysis (PCA)"),
                html.Li("K-means Clustering")
            ])
        ], md=6)

    ]),

    html.Hr(),

    # Footer
    html.P(
        "University of Virginia | DS6021 Predictive Modeling",
        className="text-center text-muted"
    )

], fluid=True)