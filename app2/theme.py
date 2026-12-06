# Shared look for every Plotly chart in the app, matching assets/theme.css
import plotly.graph_objects as go

# Tile colors from the theme, in the order charts use them
COLORS = ["#18a3bf", "#f2836b", "#1fc6a2", "#f6c35b", "#2e5b6f", "#9b7fd1", "#7aa95c", "#e46f9a"]
INK = "#1f3a47"     # dark text and reference lines
GRID = "#dbe4e7"

PLOT_TEMPLATE = go.layout.Template(layout=dict(
    font=dict(family="DM Sans, system-ui, sans-serif", color="#2b4550", size=13),
    title=dict(font=dict(color=INK, size=16)),
    colorway=COLORS,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#ffffff",
    xaxis=dict(gridcolor=GRID, linecolor=INK, zerolinecolor=GRID, ticks="outside", tickcolor=INK),
    yaxis=dict(gridcolor=GRID, linecolor=INK, zerolinecolor=GRID, ticks="outside", tickcolor=INK),
    legend=dict(bgcolor="rgba(255,255,255,0.8)"),
    hoverlabel=dict(font=dict(family="DM Sans, sans-serif")),
    colorscale=dict(sequential=[[0, "#e4f4f8"], [0.5, "#18a3bf"], [1, "#2e5b6f"]]),
))

# Make it the default, so every chart (including plotly express color choices) uses the theme colors
import plotly.io as pio
pio.templates["pricing_the_pit"] = PLOT_TEMPLATE
pio.templates.default = "pricing_the_pit"
