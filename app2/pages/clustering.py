# Import libraries
from dash import html, dcc
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path
from theme import PLOT_TEMPLATE, COLORS
from components import section, stat_card, fit_fig, chart, table_block, findings, step_title, nice_table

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
    "log_sg_upcoming_events",
    "log_artist_shows"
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
    TYPE_ORDER[0]: COLORS[1],
    TYPE_ORDER[1]: COLORS[0]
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
    title="How many shows are in each type",
    hole=0.4,
    template=PLOT_TEMPLATE
)

size_fig.update_traces(textinfo="percent+value", marker=dict(line=dict(color="#1d2b33", width=1.5)))
fit_fig(size_fig, height=380, left=20, bottom=20, legend_top=True)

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
    title="Venue size vs. artist popularity, by type",
    template=PLOT_TEMPLATE,
    labels={
        "venue_listings": "Venue's Usual Resale Listings",
        "artist_listeners": "Last.fm Listeners",
        "show_type": "Concert Type"
    }
)

fit_fig(scatter_fig, height=380, legend_top=True)

# 3. Ticket price distribution by cluster
price_fig = px.box(
    df,
    x="show_type",
    y="price_median",
    color="show_type",
    color_discrete_map=TYPE_COLORS,
    category_orders={"show_type": TYPE_ORDER},
    log_y=True,
    title="Ticket prices by show type",
    template=PLOT_TEMPLATE,
    labels={
        "show_type": "Concert Type",
        "price_median": "Median Resale Price ($)"
    }
)

price_fig.update_layout(showlegend=False, xaxis_title=None)
price_fig.update_yaxes(tickvals=[10, 20, 50, 100, 200, 500], ticktext=["$10", "$20", "$50", "$100", "$200", "$500"])
fit_fig(price_fig, height=380)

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
summary["Median Artist Listeners"] = summary["Median Artist Listeners"].map(lambda v: f"{v:,.0f}")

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
    title="Elbow method: within-cluster spread (WCSS)",
    template=PLOT_TEMPLATE,
    color_discrete_sequence=[COLORS[0]],
)

elbow_fig.update_xaxes(dtick=1)
fit_fig(elbow_fig)

# 7. Silhouette score plot
silhouette_fig = px.line(
    cluster_metrics.dropna(subset=["Silhouette"]),
    x="K",
    y="Silhouette",
    markers=True,
    title="Silhouette score by number of clusters",
    template=PLOT_TEMPLATE,
    color_discrete_sequence=[COLORS[2]],
)

silhouette_fig.update_xaxes(dtick=1)
fit_fig(silhouette_fig)

# Headline numbers
_n = summary.set_index("Concert Type")["Concerts"]
_p = summary.set_index("Concert Type")["Median Price ($)"]

# 8. Page layout
layout = dbc.Container([

    dbc.Row([
        stat_card("Show types (K)", "2", "best silhouette, elbow agrees", n=5),
        stat_card("Big venues, popular artists", f"{int(_n[TYPE_ORDER[1]]):,}", f"median ${_p[TYPE_ORDER[1]]:,.0f}", n=2),
        stat_card("Small venues, less popular", f"{int(_n[TYPE_ORDER[0]]):,}", f"median ${_p[TYPE_ORDER[0]]:,.0f}", n=1),
        stat_card("Genre KNN accuracy", "30%", "vs. 19% by chance", n=3),
    ], className="g-3 mt-1"),

    html.Div([
        html.Div("What this is", className="part-tag"),
        html.Div([
            html.H3("Are there natural types of concerts?", className="part-title"),
            html.P("K-means groups the training shows using eight standardized numeric features, without "
                   "ever seeing ticket prices. If the groups still price differently, they capture something "
                   "real about the market. Below that, a KNN classifier checks whether genre can be guessed "
                   "from the other features.", className="mb-0"),
        ]),
    ], className="part-banner"),

    # Step 1: choose K
    dbc.Row(dbc.Col(section(step_title("1", "Choose the Number of Groups"), "sec-1", [
        dbc.Row([
            dbc.Col(chart(elbow_fig, [
                "How tightly shows sit around their group center for K = 1 to 10. Lower is tighter.",
                "There's no sharp bend, but the drop slows after K = 2.",
            ]), lg=6),
            dbc.Col(chart(silhouette_fig, [
                "How clearly each show belongs to its own group rather than the next one. Higher is better.",
                "K = 2 scores highest, so we use two show types.",
            ]), lg=6),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # Step 2: the two types
    dbc.Row(dbc.Col(section(step_title("2", "Meet the Two Show Types"), "sec-2", [
        dbc.Row([
            dbc.Col(chart(size_fig, [
                "How the training shows split between the two types.",
            ]), lg=6),
            dbc.Col(chart(scatter_fig, [
                "Each dot is a show, placed by its venue's usual listings and the artist's Last.fm listeners.",
                "The two types separate mostly along venue size and artist popularity, with a fuzzy border.",
            ]), lg=6),
        ], className="g-3"),
    ])), className="g-3 mt-1"),

    # Step 3: do they price differently
    dbc.Row(dbc.Col(section(step_title("3", "Check Whether the Types Price Differently"), "sec-3", [
        dbc.Row([
            dbc.Col(chart(price_fig, [
                "Resale prices for each type (log scale). Price was not used to make the groups.",
                "Big-venue shows sell for more, so the types pick up a real price difference.",
            ]), lg=6),
            dbc.Col(table_block("Cluster characteristics", nice_table(summary),
                                "Median price, venue score, venue size and artist popularity for each type."),
                    lg=6),
        ], className="g-3"),
        findings([
            "The two types are more like two ends of a range than separate groups: the border between them "
            "is fuzzy.",
            "Even without seeing prices, the type alone explains about 13% of the variation in log price.",
        ]),
    ])), className="g-3 mt-1"),

    # KNN genre classification
    dbc.Row(dbc.Col(section("KNN Genre Classification (13_knn_genre)", "sec-4", [
        html.P("A KNN classifier tries to guess a show's genre from its other traits and price, on artists it "
               "never saw in training."),
        dbc.Row([
            stat_card("KNN accuracy", "30%", "test artists", n=3),
            stat_card("Baseline", "19%", "always guess the most common genre", n=1),
            stat_card("Genres", "11", "collapsed from Last.fm tags", n=2),
        ], className="g-3 mb-2"),
        findings([
            "KNN beats the baseline, so the other features say a little about genre.",
            "It's still wrong most of the time, so genre can't be read off the other features. That's why "
            "genre stays in the price models as its own feature.",
        ]),
    ])), className="g-3 mt-1"),

], fluid=True, className="hp-page")
