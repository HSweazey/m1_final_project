# DS 6021 Final Project: Concert Ticket Prices

Predicting resale concert ticket prices from Gametime price snapshots joined with
artist (Last.fm / MusicBrainz) and venue (SeatGeek / Census) information.

## Pipeline (run in this order)


| Step | File                                                  | Reads                                                           | Writes                  |
| ------ | ------------------------------------------------------- | ----------------------------------------------------------------- | ------------------------- |
| 01   | `0_data_collection/01_build_music_db.py`              | `data/gametime/*.csv`                                           | `data/music.db`         |
| 02   | `0_data_collection/02_music_exploration.ipynb`        | `data/music.db`                                                 | (EDA only)              |
| 03   | `0_data_collection/03_build_shows.ipynb`              | `data/music.db`                                                 | `data/shows.csv`        |
| 04   | `0_data_collection/04_build_artists_table.ipynb`      | `data/music.db`, API cache                                      | `data/artists.csv`      |
| 05   | `0_data_collection/05_build_venues.ipynb`             | `data/shows.csv`, `data/manual/`                                | `data/venues.csv`       |
| 06   | `1_data_cleaning_merging/06_cleaning_procedure.ipynb` | shared Google Sheet (shows / artists / venues tabs)             | `data/*_clean.csv`      |
| 07   | `1_data_cleaning_merging/07_joined_table.ipynb`       | `data/*_clean.csv`                                              | `data/joined_table.csv` |
| 08   | `1_data_cleaning_merging/08_feature_selection.ipynb`  | `data/joined_table.csv`                                         | `data/model_table.csv`  |
| 09   | `2_model_creation/09_linear.ipynb`                    | `data/joined_table.csv`                                         |                         |
| 10   | `2_model_creation/10_enet.ipynb`                      | `data/joined_table.csv`, `data/price_history.parquet` (missing) |                         |

Notebooks use paths relative to their own folder (`../data/...`), so open them
from the folder they live in.

## Notebooks

**`0_data_collection/`**

- `01_build_music_db.py`: creates a sqlite database from the raw Gametime .csv file `music.db`
- `02_music_exploration.ipynb`: first look at the Gametime price data in `music.db`, to see how prices behave before modeling.
- `03_build_shows.ipynb`: turns the daily price snapshots into one row per show, with artist, venue, date features and the price about 14 days before the show.
- `04_build_artists_table.ipynb`: adds artist information (popularity, genre, years active) from Last.fm and MusicBrainz.
- `05_build_venues.ipynb`: adds venue information (location, capacity, time zone, county income) from SeatGeek and the Census.

**`1_data_cleaning_merging/`**

- `06_cleaning_procedure.ipynb`: cleans the shows, artists and venues tables one at a time. No rows are filtered here.
- `07_joined_table.ipynb`: joins the three cleaned tables into one row per show and keeps only US shows with at least 3 listings.
- `08_run_eda.py`: writes an automatic HTML EDA report for any CSV or SQLite file.
- `09_feature_selection.ipynb`: builds model features, checks how they relate to each other and to price, and picks the features to keep.

**`2_model_creation/`**

- `10_enet.ipynb`: elastic net model on `joined_table.csv` joined with `music.db`/`price_history.parquet`.
- `11_linear.ipynb`: linear regression on log median price, with VIF checks and train/test splits grouped by artist.

## Folders

- `0_data_collection/`, `1_data_cleaning_merging/`, `2_model_creation/`: the pipeline above.
- `reports/eda/`: HTML reports made by `run_eda.py`. Open them in a browser.
- `docs/`: course rubric.
- `archive/`: work we no longer use, kept for reference. Contains the
  Ticketmaster-era notebooks, older versions of 06/07, the unused tixinfo
  scripts and reports, and the Nov 4 folder key. `archive/data/` is git-ignored.
- `data/` (git-ignored, get it from the shared Drive):
  - `gametime/`: raw daily resale price snapshots (main data source)
  - `music.db`: SQLite database built by step 01
  - `manual/venue_capacity_manual.csv`: hand-filled venue capacities
  - `ticketmaster/interim/*.jsonl`: **saved API answers that step 04 reuses.
    Don't delete these**, or every lookup gets repeated.
  - `ticketmaster/clean/`: old Ticketmaster pulls (only the archived notebooks use them)
  - `shows.csv`, `artists.csv`, `venues.csv` → `*_clean.csv` → `joined_table.csv` → `model_table.csv`

## The Data

### GameTime

The GameTime dataset is a record of the average ticket prices of any given concert over 30 days of listings. The ticket price information is not public, but you can request access to the data through [Rebrowser.net](https://rebrowser.net/products/datasets/gametime) for academic/research purposes. We filtered their data by music events and pulled around 2 million entries from the summer of 2026.

### LastFM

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

### SeatGeek

## Running the app

The dashboard in `app2/` runs from a fresh clone; it doesn't need the gitignored `data/` folder.

```
pip install -r app2/requirements.txt
python app2/app.py        # then open http://127.0.0.1:8051
```

The app reads small committed files in `app2/app_data/` and the saved model in `app2/models/`.
When `data/joined_table.csv`, `data/model_table_all.csv` or `data/price_history.parquet` change,
rebuild the app's copies with `python app2/build_app_data.py` and commit `app2/app_data/`.
