# Concert Ticket Price Simulator: Website Brief

Nov 23, 2026 · Fiona
Source: Claude Doc "Concert Ticket Price Simulator: Website Brief" (https://claude.ai/artifact/4mut8VmkyPESgMc3vUfMXr), copied Nov 29, 2026.

## Purpose & audience

A small, polished website where anyone can predict a concert ticket price and see why. It serves two readers: the DS 6021 class now, and recruiters later.

- **Class (due early December 2026):** shows the group's model working, in a form anyone can try.
- **Portfolio (after submission):** a link on Fiona's resume that proves she can turn messy data and a model into something an executive would understand.
- **Tone for both:** smart but non-technical. No jargon without a plain-English line next to it.

The simulator is required in spirit; the extra pages are a bonus that makes it a portfolio piece.

## Site map

Five pages: the simulator as the homepage, and four short pages that tell the story behind it.

- **Home: the simulator** — pick a show, get a price and the why
  - **How it works** — the model in plain words, no jargon
  - **The data** — Gametime, SeatGeek, Last.fm + the cleaning
  - **Findings** — what drives prices, shown in charts
  - **Team** — who did what, with links

The Data page is where Fiona's own work shows: pulling the music data and cleaning and joining the three sources. Findings can reuse the group's report charts.

## The simulator (homepage)

The homepage is the simulator: a visitor describes a show and gets a predicted price plus the reasons behind it. Everything else on the site supports this one moment.

**Inputs: a draft based on feature selection (08_feature_selection).** The team hasn't chosen the final model yet, so these fields may change. The idea: the visitor picks a few things and the app looks up the rest from our data. Gametime gives one price per show, taken about 14 days before it, so there is no seat section or date field.

- **Artist:** the app looks up Last.fm popularity, how devoted the fans are (plays per listener) and genre
- **Venue:** the app looks up the SeatGeek venue score, venue size (typical listings), whether it is in Las Vegas, and local county income
- **Day of the week**
- **Start time:** early (before 5 pm), evening (5 to 8 pm) or late (9 pm or later)
- **Optional, how many tickets are listed:** fewer than, about the same as, or more than the venue's usual; defaults to the usual

These follow the 11 features 08 recommends for a linear model. A tree or random forest may use more or different ones; most of them also come from the artist and venue, so the form should change little.

**Outputs:**

1. **Predicted price**, the main goal: one big, clear number, the typical resale price about two weeks before the show.
2. **The why:** the top 3 factors that pushed this price up or down, in plain English (for example, "Artist popularity: +$42"). The method depends on the final model: coefficients for a linear model, feature contributions (such as SHAP values) for a tree model.

**Nice-to-haves, only if time allows:** a low-to-high price range, and a comparison to similar shows.

## Look & feel

A mix of concert energy and clean analytics, aimed at what a recruiter would admire: confident, polished, and easy to read.

- **Energy at the top:** a bold, darker hero with a stage-lights feel that says "concerts" in one glance.
- **Calm where the numbers are:** the simulator and the explainer pages stay light and clean, so the price and the reasons are the focus.
- **Real, not generic:** no stock "AI website" look. Real concert photos (licensed), one strong accent colour, clear type.
- **Works on a phone:** recruiters often open links on mobile.

To do: pick 2 or 3 sites whose look you like (ticketing, festival or analytics sites) as references before design starts.

## How it gets built

**Recommended: a Python Dash app deployed on Render.** The rubric requires an app built in Dash, Flask or FastAPI and deployed publicly, so a static GitHub Pages site would not count. The pages and look in this brief carry over to Dash. Render's free tier can take up to a minute to wake up, so open the link before the demo.

**How the model connects:** the modeling team saves the final model (for example with joblib) plus two lookup tables, one row per artist and one per venue, holding the features above. The app loads them, fills in the looked-up values for the visitor's picks and predicts on the spot. If the final model is linear, "the why" is each feature's coefficient times its value, so no SHAP is needed.

**Build steps (Fiona describes, Claude builds, Fiona reacts):**

1. Finish this brief.
2. Plan the layout and flow (Impeccable `shape`).
3. Build all five pages with made-up numbers so the design can be reviewed early.
4. Plug in the final model and its features once the team chooses them.
5. Polish the details (Impeccable, Emil's skills; Taste Skill for the hero).
6. Test with messy inputs and click through everything (break-ui + Playwright).
7. Deploy on Render and share the link.

## Open questions & next steps

The big open item is which model the team picks: it decides the final feature list (08 proposes 11 for a linear model) and how "the why" is calculated. The simulator comes first, and the extra pages are a bonus that can keep improving after the early-December deadline.

- [ ] Pitch this plan to the two dashboard teammates (nothing is started, so Fiona can propose it)
- [ ] Agree who builds what on the website between Fiona and the two dashboard teammates
- [ ] Get the final feature list once the team picks a model
- [ ] Confirm the model type, which decides how "the why" is calculated
- [ ] Agree with the modeling team on the hand-off: a saved model file plus the artist and venue lookup tables
- [ ] Pick 2 or 3 reference sites for the look
- [ ] Decide on a site name
