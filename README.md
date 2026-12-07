# DS 6021 Final Project: Concert Ticket Prices

Predicting resale concert ticket prices from Gametime price snapshots joined with
artist (Last.fm / MusicBrainz) and venue (SeatGeek / Census) information.

**Question:** using only what is known about two weeks before a show (the artist, the
venue, the date and time, and how many tickets are listed), how well can we predict
a show's median resale price, and what drives it?

**Presentation:** Linked [here](https://docs.google.com/presentation/d/1Xsnr4JmObrfOR1MYL_BO_MucdQxMYDwrMlymbtJAna8/edit?usp=sharing)

## App

**Live app:** https://m1-final-project.onrender.com/
(Hosted on Render's free tier. If it has been idle, the first load can take about a minute while it wakes up.)

### Run the app locally

The app's data is already in `app2/app_data/`, so you don't need to run any notebooks first. Requires Python 3 and git.

```bash
git clone https://github.com/HSweazey/m1_final_project.git
cd m1_final_project/app2
pip install -r requirements.txt
python app.py

**Note about data:** We used the Gametime dataset from rebrowser.net and saved it on a shared Google Drive. Although we have access, the files are much too large for Github, and were given to us for academic research, and thus are not publically accessible. To see or access this data, please email us so we can figure out how to get it to you!  

## Pipeline (run in this order)


| Step | File                                                      | Reads                                                      | Writes                                                  |
| ------ | ----------------------------------------------------------- | ------------------------------------------------------------ | --------------------------------------------------------- |
| 01   | `0_data_collection/01_build_music_db.py`                  | `data/gametime/*.csv`                                      | `data/music.db`                                         |
| 02   | `0_data_collection/02_music_exploration.ipynb`            | `data/music.db`                                            | (EDA only)                                              |
| 03   | `0_data_collection/03_build_shows.ipynb`                  | `data/music.db`                                            | `data/shows.csv`                                        |
| 04   | `0_data_collection/04_build_artists_table.ipynb`          | `data/music.db`, Last.fm + MusicBrainz APIs (cached)       | `data/artists.csv`                                      |
| 05   | `0_data_collection/05_build_venues.ipynb`                 | `data/shows.csv`, SeatGeek + Census APIs (cached), `data/manual/` | `data/venues.csv`                                |
| 06   | `1_data_cleaning_merging/06_cleaning_procedure.ipynb`     | shared Google Sheet (shows / artists / venues tabs)        | `data/shows_clean.csv`, `artists_clean.csv`, `venues_clean.csv` |
| 07   | `1_data_cleaning_merging/07_joined_table.ipynb`           | `data/*_clean.csv`                                         | `data/joined_table.csv`                                 |
| 08   | `1_data_cleaning_merging/08_run_eda.py`                   | any CSV / SQLite file                                      | `reports/eda/*.html` (side tool, optional)              |
| 09   | `1_data_cleaning_merging/09_feature_selection.ipynb`      | `data/joined_table.csv`                                    | `data/model_table_all.csv`, `data/model_table_selected.csv` |
| 10A  | `2_model_creation/10A_enet_full.ipynb`                     | `data/model_table_all.csv`                                 |                                                         |
| 10B  | `2_model_creation/10B_enet_selected.ipynb`                 | `data/model_table_selected.csv`                            |                                                         |
| 11   | `2_model_creation/11_linear.ipynb`                        | `data/model_table_all.csv`, `data/model_table_selected.csv` |                                                        |
| 12   | `2_model_creation/12_knn.ipynb`                           | `data/model_table_all.csv`, `data/model_table_selected.csv` |                                                        |
| 13   | `2_model_creation/13_knn_genre.ipynb`                     | `data/model_table_all.csv`, `data/model_table_selected.csv` |                                                        |
| 14   | `2_model_creation/14_kmeans_show_types.ipynb`             | `data/model_table_all.csv`                                 |                                                         |

Notebooks use paths relative to their own folder (`../data/...`), so open them
from the folder they live in.

Every model notebook (10-14) loads the **same train/test split and CV folds** saved by 09,
so their results can be compared directly. If you change anything in 06, 07 or 09, rerun
09 and then the model notebooks.

## Notebooks

**`0_data_collection/`** FIONA ADD AI DISCLOSURES TO YOUR FILES

- `01_build_music_db.py`: creates the SQLite database `music.db` from the raw Gametime .csv files.
  - *AI Disclosure: Described the data format and uploaded sections of a notebook from Data Pipelines (Prof. Kropko) to mimic how we used SQLITE to write databases.*
- `02_music_exploration.ipynb`: first look at the Gametime price data in `music.db`, to see how prices behave before modeling.
  - *AI Disclosure: Described the layout of the data, our target variables, and what aspects of the data we wanted to explore in order to generate descriptive graphs.*
- `03_build_shows.ipynb`: turns the daily price snapshots into one row per show, with artist, venue, date features and the price about 14 days before the show.
    - *AI Disclosure: Helped to determine the correct target variable, median vs average, and complete initial show analysis.*
- `04_build_artists_table.ipynb`: adds artist information (popularity, plays per listener, genre tags, years active) from Last.fm and MusicBrainz. Saved API answers in `data/ticketmaster/interim/` are reused, so a rerun only fetches new artists.
  - *AI Disclosure: Assisted with API pull and caching data, as well as creating one singular artist table.*
- `05_build_venues.ipynb`: adds venue information (location, SeatGeek venue score, upcoming events, capacity, time zone, county income) from SeatGeek and the Census. Saved API answers are in `data/gametime/interim/`; it also writes `data/manual/venue_capacity_manual.csv` so missing capacities can be filled by hand (capacity ended up not being used as a feature).
  - *AI Disclosure: Assisted with API pull and caching data, as well as creating one singular venue table.*

**`1_data_cleaning_merging/`**

- `06_cleaning_procedure.ipynb`: loads the shows, artists and venues tables from the shared Google Sheet and cleans them one at a time (time zones, venue locations, duplicates). Apart from true duplicate shows, no rows are dropped here.
  - *AI Disclosure: Helped assess what errors/data issues may occur with saved data prior to cleaning. Also assisted with hand-checking the locations of venues SeatGeek could not match, which were stored in a manual override dictionary.*
- `07_joined_table.ipynb`: joins the three cleaned tables into one row per show, checks that the join added no duplicates, and applies every row filter in one place, with a table of how many shows each removes:
  - US shows only
  - shows whose date doesn't match the snapshot (likely rescheduled)
  - non-concerts (magic, circus, plays, musicals, party nights)
  - shows with fewer than 3 listings
  - extreme prices (above Q3 + 1.5 IQR on log price) and reseller placeholder prices
  - shows with no Last.fm popularity, artists below the low-popularity IQR fence (about 1,460 listeners), and artists under 10,000 listeners with no Last.fm tags (usually a wrong Last.fm match)
  - *AI Disclosure: Assisted with debugging.*

  This leaves 13,373 shows.
- `08_run_eda.py`: writes an automatic HTML EDA report for any CSV or SQLite file (a side tool, not a pipeline step). Reports go in `reports/eda/`.
  - *Was not created for this project specifically, grabbed from an external research project.*
- `09_feature_selection.ipynb`: builds the model features, looks at how they relate to each other and to price, makes the train/test split, and picks the features to keep:
  - **Features:** 18 candidates known on the snapshot day, e.g. `log_listeners`, `log_plays_per_listener`, `log_venue_listings`, `log_listings_vs_venue`, `sg_venue_score`, `genre` (Last.fm tags collapsed into 11 groups), `time_of_day`, `weekday`, `region`, `is_vegas`. Columns computed over days after the snapshot (e.g. `max_listings`, `n_priced_days`) are left out to avoid leakage.
  - **Selection:** VIF, forward and backward selection, RFECV and lasso each "vote" for features; the top `N_FEATURES` by votes (ties broken by R² alone) become `FINAL_FEATURES`. Also checks interaction terms (nested F-tests) and outliers / high-leverage points.
  - **Saves** `model_table_all.csv` (all candidates) and `model_table_selected.csv` (only `FINAL_FEATURES`), both with the `split` and `fold` columns.
  - *AI Disclosure: Assisted with exploring interaction terms and comparing the selected features from different models in one place. Also wrote the code to save a consistent train/test and cv-fold that was used to train all models on for consistency.*

**`2_model_creation/`**

- `10A_enet_full.ipynb` / `10B_enet_selected.ipynb`: ridge, lasso and elastic net (several `l1_ratio` values) on all candidates / the selected features, with `alpha` chosen by CV. Shows which coefficients get shrunk to 0.
  - *AI Disclosure: Used the ENet loop from class and asked AI to expand it to adapt to work on our data. Also requested graphs similar to the ones from the ENet lectures to look at how RMSE and R^2 change with alpha.*
- `11_linear.ipynb`: OLS on log price for three feature sets (all candidates, the 09 selection, and the features the elastic net kept), with coefficients read as % effects on price, VIF checks and residual plots.
  - **AI Disclosure: Had claude help in adjusting code from class to work with the project and how to adapt it to fit to this project. Also used to troubleshoot and debug code*
- `12_knn.ipynb`: KNN regression. Compares standardized KNN with KNN on Gower distance, and tunes `k` and a single weight for the categorical/binary features.
- *AI Disclosure: Used Claude to help adapt class code from KNN into a numeric predictor, especially with using Gower Distance on our selected features. All code with heavy AI usage is marked in its cell.*
- `13_knn_genre.ipynb`: KNN classification of a show's genre from its other traits and its price, to see whether genre carries information the other features don't.
- *AI Disclosure: Asked AI to help adapt the KNN regression setup from class into a KNN classifier. All code with heavy AI usage is marked in its cell.*
- `14_kmeans_show_types.ipynb`: K-means on the numeric show traits (price left out) to look for natural "types" of shows, then compares how the types price.
- *AI Disclosure: Used Claude to help adapt part of the the K-means code from class and deal with error messages. All code with heavy AI usage is marked in its cell.*

**`app2/`**

- `app.py`: initializes the Dash application and manages navigation between dashboard pages.
  - *AI Disclosure: Used ChatGPT to assist with dashboard navigation, layout, and theme configuration. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `build_app_data.py`: prepares datasets required by the Dash application.

- `components.py`: defines reusable dashboard components to maintain consistent formatting across pages.

- `price_models.py`: manages predictive models and ticket price predictions used by the application.

- `requirements.txt`: lists the Python dependencies required to run the application.

- `theme.py`: defines the shared color palette and visualization theme.
  - *AI Disclosure: Used ChatGPT to assist with selecting colors and maintaining consistent visual styling across dashboard pages. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

**`app2/pages/`**

- `clustering.py`: presents K-means clustering results and compares concert characteristics across clusters.
  - *AI Disclosure: Used ChatGPT to assist with formatting clustering visualizations, summary tables, and page layout. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `explore.py`: provides exploratory visualizations of concert data and ticket prices.
  - *AI Disclosure: Used ChatGPT to assist with organizing visualizations, formatting graphs, and improving the page layout. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `feature_selection.py`: presents feature selection methods and regularized regression results.
  - *AI Disclosure: Used ChatGPT to assist with organizing feature selection results, formatting tables and graphs, and styling summary cards. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `home.py`: introduces the project, dataset, objectives, and dashboard features.
  - *AI Disclosure: Used ChatGPT to assist with organizing project information, designing summary cards, and formatting the homepage. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `model_performance.py`: compares predictive models using evaluation metrics and visualizations.
  - *AI Disclosure: Used ChatGPT to assist with formatting model performance graphs, comparison tables, summary cards, and key findings. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `over_underpriced.py`: identifies concerts with differences between actual and predicted resale ticket prices.
  - *AI Disclosure: Used ChatGPT to assist with organizing interactive filters, formatting graphs and ranking tables, and styling summary cards. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

- `simulation.py`: provides an interactive interface for predicting concert ticket prices.
  - *AI Disclosure: Used ChatGPT to assist with organizing interactive inputs, formatting prediction results, and improving the page layout. Referenced Chapter 12 of Prof. Kropko's [Surfing the Data Pipeline](https://jkropko.github.io/surfing-the-data-pipeline/ch12.html) as a guide for developing the Dash application.*

**`app2/app_data/`**

- `price_by_days.csv`: contains ticket price information across different days before concerts.

- `shows.csv`: contains concert-level information used throughout the dashboard.

SHANE DOUBLE CHECK NUMBERS

- **Target:** `log_price`, the log of the show's median resale price about 14 days before the show. RMSE is on the log scale: an RMSE of 0.5 means a typical prediction is off by a factor of about e^0.5 ≈ 1.65.
- **Split by artist:** about 20% of shows are held out as a test set, and every show by one artist is in either train or test, never both, so test scores reflect artists the model has never seen. The split is stratified by artist popularity (`StratifiedGroupKFold`).
- **CV folds:** training shows carry a `fold` column (1-5), also grouped by artist. All tuning and feature selection use these folds; the test set is used once per model, at the end.
- **Preprocessing:** categoricals are one-hot encoded (first level dropped), then everything is standardized. Missing SeatGeek and income values are filled with training medians, and `sg_unmatched` flags the venues SeatGeek didn't match.

## Results

Test-set results on log price (lower RMSE is better). Predicting the training mean for every show gives a test RMSE of about 0.565.

| Model                                     | Notebook | CV RMSE | Test RMSE | Test R² |
| ------------------------------------------- | ---------- | --------- | ----------- | --------- |
| OLS, all candidates (18)                  | 11       | 0.497   | 0.489     | 0.249   |
| OLS, selected features (11)               | 11       | 0.498   | 0.493     | 0.240   |
| Ridge / elastic net, all candidates (18)  | 10A      | 0.496   | 0.490     | 0.247   |
| Elastic net (l1_ratio 0.75), selected features (11) | 10B | 0.497 | 0.493  | 0.239   |
| KNN, Gower distance, all candidates (18)  | 12       | 0.486   | 0.478     | 0.285   |
| KNN, Gower distance, selected features (11) | 12, app | 0.487  | 0.482     | 0.273   |

`model_performances.xlsx` is the team's running tracker of model scores.

Main findings:

- **The models explain about a quarter of the variation in price.** Linear, regularized and KNN models all land close together, so the limit is the features, not the model.
- **What raises prices:** artist popularity (Last.fm listeners) and fan devotion (plays per listener), bigger and higher-rated venues, and Las Vegas. More listings than the venue's usual, and late (9 pm+) start times, mean lower prices. Genre matters too: holding everything else fixed, latin and classical/soundtrack price highest and metal/punk lowest (about 39% below classical/soundtrack).
- **Regularization barely changes anything:** the best `alpha` values are tiny and the elastic net keeps almost every feature, consistent with the low VIFs (all under 5).
- **KNN with Gower distance** is the best model (test RMSE 0.478 on all 18 features and 0.482 on the 11 selected ones the app uses, vs. 0.493 for OLS) when the categorical features get a small weight (0.1), possibly because it can pick up combinations of features (e.g. a popular artist at a small venue).
- **Genre can't be read off the other traits** (13): the genre KNN gets 30% of test shows right, against 19% for always guessing the most common genre, which supports keeping `genre` as its own feature.
- **Show types** (14): shows split best into two fuzzy types, *big venues with popular artists* (median \$140) and *smaller venues with less popular artists* (median \$95), even though price wasn't used to make them. An earlier run isolated a cluster of wrong or nearly empty Last.fm profiles, which led to 07's low-popularity filters.

## Folders

- `0_data_collection/`, `1_data_cleaning_merging/`, `2_model_creation/`: the pipeline above.
- `app2/`: the Dash dashboard (see below).
- `reports/eda/`: HTML reports made by `08_run_eda.py`. Open them in a browser.
- `docs/`: course logistics and expectations.
- `model_performances.xlsx`: running tracker of model scores.
- `archive/`: work we no longer use, kept for reference. Contains the
  Ticketmaster-era notebooks, older versions of 06/07/09, the first version of the app,
  the unused tixinfo scripts and reports, and the Nov 4 folder key. `archive/data/` is git-ignored.
- `data/` (git-ignored, get it from the shared Drive):
  - `gametime/`: raw daily resale price snapshots (main data source)
  - `gametime/interim/*.jsonl`: saved SeatGeek and Census answers that step 05 reuses
  - `ticketmaster/interim/*.jsonl`: saved Last.fm and MusicBrainz answers that step 04 reuses.
    **Don't delete either `interim/` folder**, or every lookup gets repeated.
  - `ticketmaster/clean/`: old Ticketmaster pulls (only the archived notebooks use them)
  - `music.db`: SQLite database built by step 01
  - `manual/venue_capacity_manual.csv`: hand-filled venue capacities
  - `shows.csv`, `artists.csv`, `venues.csv` → `*_clean.csv` → `joined_table.csv` → `model_table_all.csv` / `model_table_selected.csv`
  - `price_history.parquet`: daily prices by days before the show, used only by the app's "When to Buy" page (not built by a pipeline notebook)

## Running the app

The dashboard in `app2/` runs from a fresh clone; it doesn't need the gitignored `data/` folder.


### 1. Clone the Repository

Open your terminal and run:

```bash
git clone https://github.com/HSweazey/m1_final_project.git
cd m1_final_project
```

### 2. Download the Required Data Files

Make sure the following four files are downloaded: files are all located inside the `app_data/` folder 

- `kmeans_shows_types.csv`
- `shows.csv`
- `model_table_selected.csv`
- `price_by_days.csv`

### 2. Verify the Required Data Files

The required data files are included in the `app2/app_data/`
folder. No additional downloads are required.

Your project structure should look like this:

```text
m1_final_project/
├── app2/
│   ├── app_data/
│   │   ├── kmeans_show_types.csv
│   │   ├── shows.csv
│   │   ├── model_table_selected.csv
│   │   └── price_by_days.csv
│   ├── assets/
│   ├── pages/
│   ├── app.py
│   ├── build_app_data.py
│   ├── components.py
│   ├── price_models.py
│   ├── requirements.txt
│   └── theme.py
└── README.md
```

### 3. Create a Virtual Environment

```bash
conda create -n musical_chairs python=3.11 -y
conda activate musical_chairs
```

### 4. Install the Required Packages

```bash
pip install -r app2/requirements.txt
```

### 5. Run the Dashboard

```bash
python app2/app.py
```

### 6. Access the Dashboard

Open the following URL in your web browser:

http://127.0.0.1:8051

### Dashboard Tabs

- Home
- Explore Data
- Simulation
- Feature Selection
- Model Performance
- Over/Underpriced Shows
- Concert Clustering


The app reads small committed files in `app2/app_data/`. A **Price model** picker at the top
(KNN regression by default, the best model; also Linear (OLS), Lasso, Ridge and Elastic net) drives
the Simulation, Fair Price Estimator and Over/Underpriced tabs. `app2/price_models.py` fits the five
models at start-up on `app2/app_data/model_table_selected.csv` (a copy of 09's file) with the same
settings, split and folds as notebooks 10-12, and the Model Performance tab shows the scores it computes.
Run `python app2/price_models.py` to print them. Nothing is saved with joblib, so there's no
scikit-learn version pin. The old OLS model files are kept in `archive/app/models_ols_v1/`.
When `data/joined_table.csv`, `data/model_table_all.csv`, `data/model_table_selected.csv` or
`data/price_history.parquet` change, rebuild the app's copies with `python app2/build_app_data.py`
and commit `app2/app_data/`.


## The Data
FIONA AND SHANE DOUBLE CHECK DATA SUMMARY AND ACCESS

### Gametime

The Gametime dataset is a record of the average ticket prices of any given concert over 30 days of listings. The ticket price information is not public, but you can request access to the data through [Rebrowser.net](https://rebrowser.net/products/datasets/gametime) for academic/research purposes. We filtered their data by music events and pulled around 2 million entries from the summer of 2026.

Each show gets one price: the median listing price on the snapshot day, about 14 days before the show (03).

### Last.fm and MusicBrainz

Artist information (04). [Last.fm](https://www.last.fm/api) gives each artist's listener count (popularity), play count (plays per listener, a measure of fan devotion) and user tags, which 09 collapses into 11 genre groups. [MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API) gives the artist's type (person or group), country and years active; those last two are mostly missing and aren't used as features.

Last.fm sometimes matches the wrong (often obscure) act, which shows up as a very low listener count or no tags. 07 drops the most suspicious cases, and 14 checks that no cluster of them is left.

### SeatGeek

Venue information (05). The [SeatGeek API](https://platform.seatgeek.com/) gives each venue's location (city, state, latitude/longitude), a venue score (SeatGeek's measure of how popular the venue is), its number of upcoming events and, sometimes, its capacity. Venues SeatGeek can't match are flagged with `sg_unmatched`.

### US Census

Also in 05. The [Census geocoder](https://geocoding.geo.census.gov/) turns each venue's coordinates into a county, and the American Community Survey (5-year) gives that county's median household income.

### API keys

The data-collection notebooks read API keys from a `.env` file in the repo's top folder.
Create one with these names and your own values. `.env` is git-ignored; never commit it.

```
TM_API_KEY=
SG_CLIENT_ID=
SG_APP_SECRET=
LASTFM_API_KEY=
LASTFM_SHARED_SECRET=
CENSUS_API_KEY=
```

`TM_API_KEY` is only needed for the archived Ticketmaster notebooks.

### Data cleaning decisions

Cleaning happens in four places:

- `03_build_shows.ipynb` builds one row per show (shows have multiple entries so the median price is taken to represent the show)
- `06_cleaning_procedure.ipynb` fixes each of the 3 tables by filtering out venues with no location, wrong time zones, and the same venue or artist showing up under two names (no dropping)
- `07_joined_table.ipynb` joins the cleaned shows, artists, and venues tables into one row per show, then applies all of our row filters in one place; result is data/joined_table.csv
- `09_feature_selection.ipynb` handles missing and extreme values and does feature selection. 

The table below shows how many shows each step removes (with the number script in parantheses).


| Step                                           | Shows left | Removed |
| ------------------------------------------------ | -----------: | --------: |
| Shows in the Gametime database (01)            |     48,048 |         |
| Minus festival / multi-day passes (03)         |     47,503 |     545 |
| Minus tribute / party nights (03)              |     45,933 |   1,570 |
| Minus shows with no price 10-18 days out (03)  |     29,613 |  16,320 |
| Minus duplicate shows (06)                     |     29,587 |      26 |
| Minus non-US shows (07)                        |     27,477 |   2,110 |
| Minus date doesn't match the snapshot (07)     |     27,470 |       7 |
| Minus non-concerts (07)                        |     26,660 |     810 |
| Minus fewer than 3 listings (07)               |     16,117 |  10,543 |
| Minus extreme or placeholder prices (07)       |     15,806 |     311 |
| Minus no Last.fm popularity (07)               |     14,847 |     959 |
| Minus very low Last.fm popularity (07)         |     13,508 |   1,339 |
| Minus under 10,000 listeners with no tags (07) |     13,373 |     135 |

**One row and one price per show (scripts 01, 03, 04, 05)** 

- `01_build_music_db.py` loads the raw Gametime price files and loads them into one SQLite database, data/music.db. 
  - We used a database because the data is around 2 million rows spread over several CSV files. With a database, later notebooks can pull just the rows they need. 
  - The script doesn't drop or change any data except to format dates and skip exact duplicate rows.
- `02_music_exploration.ipynb` helps us decide which columns are worth keeping, which price to predict, and whether price depends more on the show itself or on how close the show is. 
  - This shaped how we built the shows table in 03.
- `03_build_shows.ipynb` turns the daily snapshots in music.db into one row per show, with one price for each show. 
  - Took each show's median listing price from the snapshot closest to 14 days before the show. 
  - Dropped festival passes and tribute or party nights, because they don't have a single artist we can look up. 
  - Cleaned each show name into an artist name 
  - Result is data/shows.csv, with 29,613 shows
- `04_build_artists_table.ipynb` looks up each artist on Last.fm (listeners, play count, genre tags) 
  - Saves one row per artist to data/artists.csv.
- `05_build_venies.ipynb` matches each venue to SeatGeek to get its country, state, location, time zone, capacity and a popularity score. 
  - Then uses the Census to add the county's median income
  - Saves one row per venue to data/venues.csv
  - Needed because venue size and location affect price a lot, and Gametime has no country column, so this is how we tell US shows from the rest

**Fixing the tables (script 06)**

SHANE DO THIS SECTION

- **Venue locations:** SeatGeek didn't match 591 venues (about a quarter of shows), so they had no country, state or time zone. 372 were filled from SeatGeek-matched venues in the same city, but only when all of those venues agreed. The other 222, plus city names shared by several places (Portland OR / ME, Columbia MO / SC), were checked by hand (**with help from AI**) and stored in a dictionary that overrides the same-city guess; it corrected 43 guesses. In the end 75% of shows have a SeatGeek location, 16% a same-city one, 9% a hand-checked one, and 194 shows (13 venues) are still unknown. `location_source` records which.
- **Time zones:** Gametime gives start times in UTC, and `03_build_shows.ipynb` used a rough UTC − 6 hours. We first confirmed the times really are UTC (Eastern shows peak about 3 hours earlier in UTC than Pacific shows), replaced 9 SeatGeek time zones that didn't fit the venue's state, then converted every show to its venue's local time and rebuilt weekday, weekend, month and hour. This changed the hour for most shows and the weekday for 266. 170 shows with no time zone keep the rough estimate.
- **Duplicate venues and artists:** venue keys that matched the same SeatGeek venue (4) and artist keys that matched the same Last.fm artist (35, for example "A.J. Croce" and "AJ Croce") were merged into the key with the most shows. This keeps one artist from landing in both train and test under two names.
- **Duplicate shows:** the same artist, venue and start time under two event IDs (26 shows) keeps only the copy with the most listings. Early and late shows on the same night are kept as separate shows.
- **Low-confidence Last.fm matches:** 31 artists where Last.fm returned a fairly different name. Most were the right artist under an alias or another alphabet, so we kept them (`FIX_BAD_MATCHES = False`).
- **Venue capacity is not used:** SeatGeek has it for only about 19% of shows. `venue_listings` (the venue's median listings on the snapshot day) stands in for venue size.
- No shows are filtered in 06 except true duplicates, so all filters live in one place in 07.

**Filters (07)**

07 first checks that the join adds no rows and no duplicates, then filters based on:

- **US shows only**, by venue country from SeatGeek or the hand-checked list. Venues whose country is still unknown are dropped too (`KEEP_UNKNOWN_COUNTRY = False`). Most dropped shows are in Canada (1,319) and the UK (316).
- **Date doesn't match the snapshot:** the show date minus the snapshot date doesn't equal `days_to_show`, which usually means the show was rescheduled.
- **Not a concert:** magic acts, circus, plays, musicals and party nights by name (e.g. Tape Face, Cirque du Soleil, Emo Nite), and any artist Last.fm tags as comedy or stand-up.
- **Fewer than 3 listings:** with one or two listings a single seller sets the price, so it says little about what the show is worth. This is by far the largest filter.
- **Extreme prices:** above Q3 + 1.5 × IQR on log price, and reseller placeholder prices (a median above \$1,000 that is more than 10 times the cheapest ticket).
- **No Last.fm popularity:** impossible to impute since it is entirely dependent on the artist.
- **Very low popularity:** below Q1 − 1.5 × IQR on log listeners (about 1,460 listeners). These are usually Last.fm matching an obscure act with the same name or these artists are not well enough known to help the model (creates noise).
- **Under 10,000 listeners and no Last.fm tags:** missing tags usually mean a wrong LastFM data match or missing data, so we drop them.

**Missing values and leakage (09)**

SHANE CHECK THIS SECTION

- `artist_country`, `year_formed` and `years_active` are 86-88% missing and aren't used.
- SeatGeek venue score, upcoming events and county income are missing for about 21% of shows (unmatched venues). They're filled with the training median so nothing leaks from the test set, and `sg_unmatched` flags those venues.
- Columns computed over the whole time Gametime tracked a show (`max_listings`, `n_priced_days`, `median_max_listings`) include days after the snapshot, so they're left out to avoid leakage.
- We flags 89 outliers, 754 high-leverage and 588 influential shows, but keep them all. Dropping shows just because the model fits them badly wouldn't make sense.
