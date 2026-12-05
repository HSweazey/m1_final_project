"""Concert Ticket Price Simulator: the Dash app's entry point.

Run locally:   python app/app.py        (then open http://127.0.0.1:8050)
On Render:     gunicorn app:server      (Render runs this from inside app/)

Each file in pages/ registers one page; this file only builds the shell around them
(nav bar on top, the current page below, footer).
"""
import dash
import dash_bootstrap_components as dbc
from dash import Dash, dcc, html

FONTS = ("https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800;900"
         "&family=Manrope:wght@400;500;600;700;800&display=swap")

app = Dash(
    __name__,
    use_pages=True,  # look in pages/ and give each file its own URL
    external_stylesheets=[dbc.themes.BOOTSTRAP, FONTS],
    title="Concert Ticket Price Simulator",
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],  # phone layout
)
server = app.server  # gunicorn on Render looks for this name

# Home hero photos (assets/venues/), in rotation order: photographer + the photo's Pexels page
PHOTO_CREDITS = [
    ("Erik Mclean", "https://www.pexels.com/photo/group-of-people-watching-live-performance-4061421/"),
    ("Soly Moses", "https://www.pexels.com/photo/crowd-in-a-live-concert-12699165/"),
    ("Sebastian Ervi", "https://www.pexels.com/photo/people-standing-on-stage-in-front-of-crowd-1763068/"),
    ("Johannes Havn", "https://www.pexels.com/photo/people-lift-a-person-2417730/"),
    ("Wendy Wei", "https://www.pexels.com/photo/silhouette-photography-of-people-on-theater-1714361/"),
]

# Nav links in the order each page sets with `order=` in register_page
nav_links = [
    dbc.NavItem(dbc.NavLink(page["name"], href=page["relative_path"], active="exact"))
    for page in sorted(dash.page_registry.values(), key=lambda p: p["order"])
]

navbar = dbc.Navbar(
    dbc.Container([
        dbc.NavbarBrand("Ticket Price Simulator", href="/", class_name="brand"),  # site name: still an open question
        dbc.NavbarToggler(id="nav-toggle"),
        dbc.Collapse(dbc.Nav(nav_links, navbar=True, class_name="ms-auto"), id="nav-collapse", navbar=True),
    ]),
    dark=True,
    class_name="site-nav",
)

app.layout = html.Div([
    dcc.Location(id="url"),  # lets the scroll-to-section callback below see the #anchor
    dcc.Store(id="scroll-done"),  # does nothing; Dash needs every callback to have an output
    navbar,
    html.Main(dash.page_container),  # the current page is drawn here
    html.Footer(
        dbc.Container([
            html.Span("DS 6021 final project"),
            html.Span("Gametime data via Rebrowser · demo numbers until the model is final"),
            # Home-page hero photos, all from Pexels (free license); in rotation order
            html.Span(["Photos on Pexels: ", *[
                part
                for i, (name, url) in enumerate(PHOTO_CREDITS)
                for part in ([", "] if i else []) + [html.A(name, href=url, target="_blank", rel="noopener")]
            ]], className="photo-credits"),
        ], class_name="footer-inner"),
        className="site-footer",  # html.* components spell it className; dbc.* spell it class_name
    ),
])


# Open and close the nav menu on phones (the toggler only shows on narrow screens)
@app.callback(
    dash.Output("nav-collapse", "is_open"),
    dash.Input("nav-toggle", "n_clicks"),
    dash.State("nav-collapse", "is_open"),
    prevent_initial_call=True,
)
def toggle_nav(n_clicks, is_open):
    return not is_open


# Links like /how-it-works#why-99: Dash draws the page after the browser looks for #why-99,
# so the browser can't jump there itself. This runs in the browser, waits for the section
# to exist, then scrolls to it (or to the top for a link with no #section).
app.clientside_callback(
    """
    function(hash, pathname) {
        const id = (hash || "").replace("#", "");
        let tries = 0;
        const go = () => {
            const el = id ? document.getElementById(id) : null;
            if (el) { el.scrollIntoView({behavior: "smooth", block: "start"}); return; }
            if (id && tries++ < 20) { setTimeout(go, 100); return; }
            if (!id) { window.scrollTo(0, 0); }
        };
        go();
        return id;
    }
    """,
    dash.Output("scroll-done", "data"),
    dash.Input("url", "hash"),
    dash.Input("url", "pathname"),
)


if __name__ == "__main__":
    app.run(debug=True)
