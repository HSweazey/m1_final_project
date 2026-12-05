"""How it works: the model in plain words, no jargon.
Sections with an id are link targets from the simulator page (/how-it-works#<id>)."""
import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

import archive.app.predictor as predictor
from archive.app.components import page_hero, panel

dash.register_page(__name__, path="/how-it-works", name="How It Works", order=1)

BEHIND = [
    ("Artist", "Popularity (Last.fm listeners), fan devotion (plays per listener), genre"),
    ("Venue", "Venue popularity (SeatGeek score), venue size (typical tickets listed), "
              "Las Vegas or not, county median income"),
    ("Day", "Day of the week, in the venue's local time"),
    ("Start time", "Early (before 5 pm), evening (5 to 9 pm) or late (9 pm or later)"),
    ("Tickets for sale", "How many tickets are listed compared with a typical show at that venue"),
]

layout = html.Div([
    page_hero("How It Works", "From a show you describe to a price you can check, in four steps."),
    dbc.Container([
        panel("The Four Steps", html.Ol([
            html.Li("You pick the artist, venue, day and start time."),
            html.Li("We look up facts about that artist and venue: popularity, venue size, local income."),
            html.Li("The model turns those facts into the typical resale price two weeks before the show."),
            html.Li("It shows which factors moved the price most, in dollars."),
        ], className="steps")),

        panel("What's Behind Each Choice",
              html.P("You make five choices; the model uses the facts behind them. This list follows the "
                     "features our feature selection recommends, and may change once the team picks the "
                     "final model.", className="lede"),
              html.Div([html.Div([html.Span(choice, className="source-name"),
                                  html.Span(facts, className="source-what")], className="source behind")
                        for choice, facts in BEHIND], className="sources mt-3"),
              id="inputs"),

        panel(f"The Starting Point: Why ${predictor.BASE_PRICE}?",
              html.P([f"Every breakdown starts from a typical show. ${predictor.BASE_PRICE} is the median "
                      "resale price about two weeks out across the 29,613 shows we priced: half were listed "
                      "for more, half for less. Each bar then shows how far this show's artist, venue, day, "
                      "start time and tickets for sale move it from there."], className="lede"),
              html.P("The demo uses this median. The final model will start from its own baseline, the price "
                     "it predicts for a reference show, and this section will say what that show is.",
                     className="lede mt-3"),
              id="why-99"),

        panel("Artist Not Listed?",
              html.P("The list only includes artists we have data for: their shows had resale prices on "
                     "Gametime, and Last.fm could tell us how popular they are.", className="lede"),
              html.P(["The model never uses an artist's name, only their popularity, how devoted their fans "
                      "are, and their genre. So pick an artist with a similar following in the same genre, "
                      "and the price will be close to what the model would give yours. ",
                      dcc.Link("Back to the simulator", href="/")], className="lede mt-3"),
              id="artist-not-listed"),

        panel("Venue Not Listed?",
              html.P("The list only includes venues we have data for: US venues that hosted shows with "
                     "resale prices on Gametime during our data window.", className="lede"),
              html.P(["The model never uses a venue's name, only how popular it is, how big it is, whether "
                      "it's in Las Vegas, and the local income where it sits. So pick a venue of a similar "
                      "size and popularity, ideally in the same city or region, and the price will be close "
                      "to what the model would give yours. ",
                      dcc.Link("Back to the simulator", href="/")], className="lede mt-3"),
              id="venue-not-listed"),

        panel("What the Model Learned From",
              html.P("About 15,000 US concerts on Gametime, July to November 2026. The model and its exact "
                     "inputs are still being chosen; this page gets the plain-English version once they are.",
                     className="lede")),
    ], class_name="page-wrap"),
])
