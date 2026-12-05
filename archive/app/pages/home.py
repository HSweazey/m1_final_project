"""Home page: the simulator. A visitor describes a show and gets a price plus the why."""
import re

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, callback, ctx, dcc, html

import archive.app.predictor as predictor

dash.register_page(__name__, path="/", name="Simulator", order=0)


# ---------- form ----------
def field(label, control, label_for=None, help_text=None, aside=None):
    """A labelled control: label (+ optional link on the right), control, optional small help line."""
    head = html.Div([html.Label(label, htmlFor=label_for, className="field-label"), aside],
                    className="field-head")
    parts = [head, control]
    if help_text is not None:
        parts.append(help_text if not isinstance(help_text, str) else html.P(help_text, className="field-help"))
    return html.Div(parts, className="field")


def pills(id_, options, value):
    """Segmented pill buttons: Bootstrap's radio-as-button pattern, restyled in style.css."""
    return dbc.RadioItems(
        id=id_, options=options, value=value,
        class_name="pill-group", input_class_name="btn-check",
        label_class_name="pill", label_checked_class_name="pill-on",
    )


artist_names = list(predictor.ARTISTS)
venue_names = list(predictor.VENUES)

form = html.Section([
    html.H2("The Show", className="panel-title"),
    field("Artist",
          dcc.Dropdown(artist_names, artist_names[0], id="in-artist", clearable=False, className="select"),
          "in-artist",
          aside=dcc.Link("Artist not listed?", href="/how-it-works#artist-not-listed", className="field-link")),
    field("Venue",
          dcc.Dropdown(venue_names, venue_names[0], id="in-venue", clearable=False, className="select"),
          "in-venue",
          help_text=html.P(id="venue-where", className="field-help"),
          aside=dcc.Link("Venue not listed?", href="/how-it-works#venue-not-listed", className="field-link")),
    field("Day", pills("in-weekday", [{"label": d[:3], "value": d} for d in predictor.WEEKDAYS], "Saturday")),
    field("Start time",
          dbc.Input(id="in-start", type="time", value="19:30", step=900, class_name="time-input"),
          "in-start",
          help_text=html.P(id="start-band", className="field-help")),
    field("Tickets for sale", pills("in-listings", predictor.LISTINGS, "Typical"),
          help_text="Compared with a typical show at this venue. When more tickets are listed, "
                    "resale prices usually come down."),
], className="panel panel-form")

# ---------- price card ----------
price_card = html.Section([
    html.H2("Expected Resale Price", className="price-title"),
    html.Div(id="out-price", className="price-figure"),
    html.P("Typical listed price, about two weeks before the show", className="price-note"),
    html.P(id="out-summary", className="price-summary"),
], className="price-card", **{"aria-live": "polite"})


# ---------- the breakdown chart ----------
def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def bar_row(key, label, sub=False, detail=False):
    """One row: label (+ small detail), a diverging bar track, the dollar amount.
    Bars and amounts have pattern-matching ids so one callback can update them all."""
    return html.Div([
        html.Span([html.Span(label, className="bd-name"),
                   html.Span(id={"type": "bd-detail", "key": key}, className="bd-detail") if detail else None],
                  className="bd-label"),
        html.Div([html.Span(className="bd-axis"),
                  html.Span(id={"type": "bd-bar", "key": key}, className="bd-bar")], className="bd-track"),
        html.Span(id={"type": "bd-amt", "key": key}, className="bd-amount"),
    ], className="bd-row" + (" bd-sub" if sub else ""))


# Build the rows once from the predictor's structure; the callback only fills in numbers,
# so an expanded group stays open while the visitor changes inputs.
_, template = predictor.predict(artist_names[0], venue_names[0], "Saturday", "19:30", "Typical")
rows = []
for group, _, parts in template:
    if parts:
        rows.append(html.Details([
            html.Summary(bar_row(slug(group), group), className="bd-summary"),
            html.Div([bar_row(slug(f"{group}-{p}"), p, sub=True, detail=True) for p, _ in parts],
                     className="bd-parts"),
        ], className="bd-group"))
    else:
        rows.append(bar_row(slug(group), group))

bridge = html.Section([
    html.H2("What Moved the Price", className="panel-title"),
    html.P(["Each bar starts at a typical show (", html.Strong(f"${predictor.BASE_PRICE}"),
            ") and shows how many dollars that factor adds or removes. "
            "Open Artist or Venue to see the pieces behind them."], className="panel-note"),
    dcc.Link(f"Why ${predictor.BASE_PRICE}?", href="/how-it-works#why-99", className="note-link"),
    html.Div(rows, className="bd"),
    html.P("Demo numbers. The real model plugs in once the team picks it.", className="demo-flag"),
], className="panel panel-bridge")

layout = html.Div([
    html.Section([
        # five venue photos that crossfade (style.css); decorative, so hidden from screen readers
        html.Div([html.Div(className=f"slide slide-{i}") for i in range(1, 6)], className="hero-slides",
                 **{"aria-hidden": "true"}),
        html.Div([html.Span(className=f"blob blob-{i}") for i in (1, 2, 3)], className="blobs",
                 **{"aria-hidden": "true"}),
        dbc.Container([
            html.H1(["What's This", html.Br(), "Ticket Worth?"], className="hero-title"),
            html.P("Describe a concert. See the resale price our model expects two weeks out, "
                   "and exactly what pushed it up or down.", className="hero-sub"),
        ], class_name="hero-inner"),
    ], className="hero hero-home"),
    dbc.Container(dbc.Row([
        dbc.Col(form, lg=5, class_name="mb-4"),
        dbc.Col([price_card, bridge], lg=7, class_name="mb-4"),
    ], class_name="g-4"), class_name="sim-wrap"),
])


# ---------- callbacks ----------
def money(d):
    return "±$0" if d == 0 else f"{'+' if d > 0 else '−'}${abs(d)}"


@callback(Output("venue-where", "children"), Input("in-venue", "value"))
def show_location(venue):
    where = predictor.VENUES.get(venue, {}).get("where", "")
    return f"{where}. Location counts through the Las Vegas and local income factors."


@callback(Output("start-band", "children"), Input("in-start", "value"))
def show_band(start_time):
    band = predictor.time_category(start_time)
    return f"Counts as {band[1]}." if band else "Enter a time like 7:30 PM."


@callback(
    Output("out-price", "children"),
    Output("out-summary", "children"),
    Output({"type": "bd-bar", "key": ALL}, "style"),
    Output({"type": "bd-bar", "key": ALL}, "className"),
    Output({"type": "bd-amt", "key": ALL}, "children"),
    Output({"type": "bd-amt", "key": ALL}, "className"),
    Output({"type": "bd-detail", "key": ALL}, "children"),
    Input("in-artist", "value"),
    Input("in-venue", "value"),
    Input("in-weekday", "value"),
    Input("in-start", "value"),
    Input("in-listings", "value"),
)
def update_price(artist, venue, weekday, start_time, listings):
    price, breakdown = predictor.predict(artist, venue, weekday, start_time, listings)

    # every row's dollars, keyed like the ids built in the layout
    dollars = {}
    for group, total, parts in breakdown:
        dollars[slug(group)] = total
        for part, d in parts:
            dollars[slug(f"{group}-{part}")] = d
    a = predictor.ARTISTS.get(artist, {})
    v = predictor.VENUES.get(venue, {})
    details = {"artist-genre": a.get("genre", ""),
               "venue-las-vegas": "Yes" if v.get("where", "").startswith("Las Vegas") else "No",
               "venue-local-income": v.get("where", "")}

    scale = max((abs(d) for d in dollars.values()), default=0) or 1

    def bar(d):
        side = {"left": "50%"} if d >= 0 else {"right": "50%"}
        return {**side, "width": f"{abs(d) / scale * 50:.1f}%"}

    def tone(d):
        return "up" if d > 0 else "down" if d < 0 else ""

    # ctx.outputs_list gives the ids in layout order for each ALL output
    bar_keys = [o["id"]["key"] for o in ctx.outputs_list[2]]
    amt_keys = [o["id"]["key"] for o in ctx.outputs_list[4]]
    det_keys = [o["id"]["key"] for o in ctx.outputs_list[6]]

    reasons = predictor.top_reasons({group: total for group, total, _ in breakdown})
    summary = ("Biggest factors: " + " · ".join(reasons)) if reasons else \
        "The plain-English top 3 appear here once top_reasons() is written."

    return (
        f"${price:,.0f}",
        summary,
        [bar(dollars.get(k, 0)) for k in bar_keys],
        [f"bd-bar {tone(dollars.get(k, 0))}" for k in bar_keys],
        [money(dollars.get(k, 0)) for k in amt_keys],
        [f"bd-amount {tone(dollars.get(k, 0))}" for k in amt_keys],
        [details.get(k, "") for k in det_keys],
    )
