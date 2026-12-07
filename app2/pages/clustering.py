# Import libraries
from dash import html, dcc
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path
from theme import PLOT_TEMPLATE

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "app_data" 

# Load updated model data
df = pd.read_csv(DATA_DIR / "model_table_selected.csv")

# Use training concerts only
df = df[df["split"] == "train"].copy().reset_index(drop=True)

# Import clustering libraries
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# Selected numeric features
FEATS = [
    "sg_venue_score",
    "log_venue_listings",
    "log_listeners",
    "log_median_income",
    "log_listings_vs_venue",
    "log_plays_per_listener",
    "log_sg_upcoming_events"
]

# Standardize the selected numeric features
Z = StandardScaler().fit_transform(df[FEATS])

# Fit K-means with two clusters
kmeans = KMeans(
    n_clusters=2,
    n_init=20,
    random_state=0
)

df["cluster"] = kmeans.fit_predict(Z)

# Renumber clusters by average venue listings
order = df.groupby("cluster")["log_venue_listings"].mean().sort_values().index

cluster_map = {
    old: i + 1 for i, old in enumerate(order)
}

df["cluster"] = df["cluster"].map(cluster_map)

# Assign concert type names
TYPE_NAMES = {
    1: "Small venues, less popular artists",
    2: "Big venues, popular artists"
}

df["show_type"] = df["cluster"].map(TYPE_NAMES)

# Convert logged variables to original units
df["venue_listings"] = np.exp(df["log_venue_listings"])
df["artist_listeners"] = np.exp(df["log_listeners"])

# Cluster names and colors
TYPE_ORDER = [
    "Small venues, less popular artists",
    "Big venues, popular artists"
]

TYPE_COLORS = {
    TYPE_ORDER[0]: "#f2836b",
    TYPE_ORDER[1]: "#18a3bf"
}

# 1. Cluster size distribution
cluster_counts = df["show_type"].value_counts().reset_index()
cluster_counts.columns = ["show_type", "count"]

size_fig = px.pie(
    cluster_counts,
    names="show_type",
    values="count",
    color="show_type",
    color_discrete_map=TYPE_COLORS,
    category_orders={"show_type": TYPE_ORDER},
    title="Distribution of Concert Types",
    hole=0.4,
    template=PLOT_TEMPLATE
)

size_fig.update_traces(
    textinfo="percent+value"
)

# 2. Concert cluster scatterplot
scatter_fig = px.scatter(
    df,
    x="venue_listings",
    y="artist_listeners",
    color="show_type",
    color_discrete_map=TYPE_COLORS,
    category_orders={"show_type": TYPE_ORDER},
    hover_name="name",
    hover_data=["venue", "genre", "price_median"],
    log_x=True,
    log_y=True,
    opacity=0.5,
    title="Concert Types: Venue Size vs. Artist Popularity",
    template=PLOT_TEMPLATE,
    labels={
        "venue_listings": "Venue's Usual Resale Listings",
        "artist_listeners": "Last.fm Listeners",
        "show_type": "Concert Type"
    }
)

# 3. Ticket price distribution by cluster
price_fig = px.box(
    df,
    x="show_type",
    y="price_median",
    color="show_type",
    color_discrete_map=TYPE_COLORS,
    category_orders={"show_type": TYPE_ORDER},
    log_y=True,
    title="Ticket Prices by Concert Type",
    template=PLOT_TEMPLATE,
    labels={
        "show_type": "Concert Type",
        "price_median": "Median Resale Price ($)"
    }
)

price_fig.update_layout(showlegend=False)

# 4. Cluster summary table
summary = df.groupby("show_type").agg(
    Concerts=("name", "size"),
    Median_Price=("price_median", "median"),
    Venue_Score=("sg_venue_score", "mean"),
    Usual_Listings=("venue_listings", "median"),
    Artist_Listeners=("artist_listeners", "median")
).reindex(TYPE_ORDER).reset_index()

summary.columns = [
    "Concert Type",
    "Concerts",
    "Median Price ($)",
    "Average Venue Score",
    "Median Venue Listings",
    "Median Artist Listeners"
]

summary = summary.round(2)

# 5. Evaluate different numbers of clusters
from sklearn.metrics import silhouette_score

results = []

for k in range(1, 11):

    model = KMeans(
        n_clusters=k,
        n_init=20,
        random_state=0
    ).fit(Z)

    results.append({
        "K": k,
        "WCSS": model.inertia_,
        "Silhouette": (
            silhouette_score(
                Z,
                model.labels_,
                sample_size=2000,
                random_state=0
            ) if k > 1 else np.nan
        )
    })

cluster_metrics = pd.DataFrame(results)

# 6. Elbow plot
elbow_fig = px.line(
    cluster_metrics,
    x="K",
    y="WCSS",
    markers=True,
    title="Elbow Method",
    template=PLOT_TEMPLATE
)

elbow_fig.update_xaxes(dtick=1)

# 7. Silhouette score plot
silhouette_fig = px.line(
    cluster_metrics.dropna(subset=["Silhouette"]),
    x="K",
    y="Silhouette",
    markers=True,
    title="Silhouette Scores by Number of Clusters",
    template=PLOT_TEMPLATE
)

silhouette_fig.update_xaxes(dtick=1)

# 8. Page layout
layout = dbc.Container([

    html.H2("Concert Clustering"),

    html.P(
        "K-means clustering identifies groups of concerts "
        "based on seven standardized numeric features, "
        "without using ticket prices."
    ),

    # Concert type distribution and scatterplot
    dbc.Row([

        dbc.Col([

            html.Section([

                html.H3(
                    "Concert Type Distribution",
                    className="hp-section-title"
                ),

                html.Div([

                    dcc.Graph(figure=size_fig),

                    html.P(
                        "This chart shows the number and percentage "
                        "of concerts assigned to each cluster.",
                        className="chart-note"
                    )

                ], className="chart-block")

            ], className="hp-section hp-sec-1")

        ], md=5),

        dbc.Col([

            html.Section([

                html.H3(
                    "Concert Cluster Scatterplot",
                    className="hp-section-title"
                ),

                html.Div([

                    dcc.Graph(figure=scatter_fig),

                    html.P(
                        "This scatterplot illustrates how concerts are "
                        "grouped based on typical venue resale listings "
                        "and artist popularity.",
                        className="chart-note"
                    )

                ], className="chart-block")

            ], className="hp-section hp-sec-2")

        ], md=7)

    ], className="g-3 mb-4"),

    # Ticket price distribution
    html.Section([

        html.H3(
            "Ticket Price Distribution",
            className="hp-section-title"
        ),

        html.Div([

            dcc.Graph(figure=price_fig),

            html.P(
                "This boxplot compares the distribution of "
                "median resale ticket prices across the two clusters.",
                className="chart-note"
            )

        ], className="chart-block")

    ], className="hp-section hp-sec-3 mb-4"),

    # Cluster characteristics table
    html.Section([

        html.H3(
            "Cluster Characteristics",
            className="hp-section-title"
        ),

        html.Div([

            dbc.Table.from_dataframe(
                summary,
                striped=True,
                bordered=True,
                hover=True,
                responsive=True
            )

        ], className="scroll-table"),

        html.P(
            "This table summarizes the key characteristics of each "
            "cluster, including ticket prices, venue characteristics, "
            "and artist popularity.",
            className="chart-note"
        )

    ], className="hp-section hp-sec-4 mb-4"),

    # Selecting the number of clusters
    html.Section([

        html.H3(
            "Selecting the Number of Clusters",
            className="hp-section-title"
        ),

        dbc.Row([

            dbc.Col([

                html.Div([

                    dcc.Graph(figure=elbow_fig),

                    html.P(
                        "This graph helps identify an appropriate number "
                        "of clusters by examining the decrease in WCSS.",
                        className="chart-note"
                    )

                ], className="chart-block")

            ], md=6),

            dbc.Col([

                html.Div([

                    dcc.Graph(figure=silhouette_fig),

                    html.P(
                        "This graph evaluates how well concerts fit "
                        "within their assigned clusters and how distinct "
                        "the clusters are from one another.",
                        className="chart-note"
                    )

                ], className="chart-block")

            ], md=6)

        ], className="g-3")

    ], className="hp-section hp-sec-5 mb-4")

], fluid=True)
