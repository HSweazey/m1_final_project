"""Placeholder predictor: MADE-UP numbers so the site can be built and reviewed
before the team picks the final model.

When the model is chosen, replace the tables below and `predict()` with code that loads the
saved model and the artist/venue lookup tables. The page code only calls `predict()`,
`time_category()` and `top_reasons()`, so nothing else has to change.

The factor names follow 08_feature_selection's recommended features (a proposal, not the
final list): artist -> popularity, fan devotion, genre; venue -> venue popularity, venue size,
Las Vegas, local income; plus day, start time and tickets for sale.
"""

# $; demo starting point = the median resale price (~14 days out) across the 29,613 priced
# shows in 03_build_shows. The real model's starting point replaces it.
BASE_PRICE = 99

# Made-up dollar effects per artist, split into the pieces the model would look up
ARTISTS = {
    "Foo Fighters":        {"genre": "Rock/indie", "Popularity": 60,  "Fan devotion": 15, "Genre": 10},
    "Melanie Martinez":    {"genre": "Pop",        "Popularity": 22,  "Fan devotion": 14, "Genre": 4},
    "5 Seconds of Summer": {"genre": "Pop",        "Popularity": 18,  "Fan devotion": 9,  "Genre": -2},
    "Houndmouth":          {"genre": "Folk",       "Popularity": -10, "Fan devotion": 2,  "Genre": -4},
    "Bumpin Uglies":       {"genre": "Other",      "Popularity": -22, "Fan devotion": 1,  "Genre": -9},
}
ARTIST_PARTS = ["Popularity", "Fan devotion", "Genre"]

# Made-up dollar effects per venue; city/state are real
VENUES = {
    "Red Rocks Amphitheatre (Morrison)":    {"where": "Morrison, CO",  "Venue popularity": 20, "Venue size": 12, "Las Vegas": 0,  "Local income": 3},
    "Spectrum Center (Charlotte)":          {"where": "Charlotte, NC", "Venue popularity": 10, "Venue size": 14, "Las Vegas": 0,  "Local income": -4},
    "Westgate Resort & Casino (Las Vegas)": {"where": "Las Vegas, NV", "Venue popularity": 6,  "Venue size": -4, "Las Vegas": 24, "Local income": 2},
    "House of Blues (Houston)":             {"where": "Houston, TX",   "Venue popularity": -6, "Venue size": -10, "Las Vegas": 0, "Local income": 1},
    "The Admiral (Omaha)":                  {"where": "Omaha, NE",     "Venue popularity": -12, "Venue size": -9, "Las Vegas": 0, "Local income": -4},
}
VENUE_PARTS = ["Venue popularity", "Venue size", "Las Vegas", "Local income"]

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_EFFECT = {"Saturday": 12, "Friday": 4, "Sunday": 2, "Thursday": -6}  # other days: 0

# 08 groups start times into three bands; a typed time is placed in one of them
TIME_BANDS = [(17, "early", "an early show (before 5 pm)", -3),
              (21, "evening", "an evening show (5 to 9 pm)", 0),
              (24, "late", "a late show (9 pm or later)", -14)]

LISTINGS = ["Fewer", "Typical", "More"]
LISTINGS_EFFECT = {"Fewer": 10, "Typical": 0, "More": -9}


def time_category(hhmm):
    """'19:30' -> (band key, plain-English band, dollar effect). Unreadable input -> None."""
    try:
        hour = int(str(hhmm).split(":")[0])
    except (ValueError, IndexError):
        return None
    if not 0 <= hour <= 23:
        return None
    return next((key, text, dollars) for limit, key, text, dollars in TIME_BANDS if hour < limit)


def predict(artist, venue, weekday, start_time, listings):
    """Return (price in $, breakdown).

    breakdown: list of (group name, group total in $, [(part name, $), ...]) in display order;
    groups with no parts (day, start time, tickets) have an empty parts list.
    """
    a = ARTISTS.get(artist, {})
    v = VENUES.get(venue, {})
    band = time_category(start_time)
    artist_parts = [(p, a.get(p, 0)) for p in ARTIST_PARTS]
    venue_parts = [(p, v.get(p, 0)) for p in VENUE_PARTS]
    breakdown = [
        ("Artist", sum(d for _, d in artist_parts), artist_parts),
        ("Venue", sum(d for _, d in venue_parts), venue_parts),
        ("Day of the week", WEEKDAY_EFFECT.get(weekday, 0), []),
        ("Start time", band[2] if band else 0, []),
        ("Tickets for sale", LISTINGS_EFFECT.get(listings, 0), []),
    ]
    price = max(5, BASE_PRICE + sum(total for _, total, _ in breakdown))  # Gametime's $5 floor
    return price, breakdown


def top_reasons(contributions, n=3):
    """Turn {factor: dollar effect} into the n plain-English lines shown under the price,
    e.g. ["Artist: +$85", "Start time: -$14", ...].
    """
    # TODO(human): choose which factors to show and how to word them.
    return []
