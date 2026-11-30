# DS 6021 Final Project: Concert Ticket Prices

Predicting resale concert ticket prices from Gametime price snapshots joined with
artist (Last.fm / MusicBrainz) and venue (SeatGeek / Census) information.

## Pipeline (run in this order)

| Step | File | Reads | Writes |
|---|---|---|---|
| 01 | `0_data_collection/01_build_music_db.py` | `data/gametime/*.csv` | `data/music.db` |
| 02 | `0_data_collection/02_music_exploration.ipynb` | `data/music.db` | (EDA only) |
| 03 | `0_data_collection/03_build_shows.ipynb` | `data/music.db` | `data/shows.csv` |
| 04 | `0_data_collection/04_build_artists_table.ipynb` | `data/music.db`, API cache | `data/artists.csv` |
| 05 | `0_data_collection/05_build_venues.ipynb` | `data/shows.csv`, `data/manual/` | `data/venues.csv` |
| 06 | `1_data_cleaning_merging/06_cleaning_procedure.ipynb` | shared Google Sheet (shows / artists / venues tabs) | `data/*_clean.csv` |
| 07 | `1_data_cleaning_merging/07_joined_table.ipynb` | `data/*_clean.csv` | `data/joined_table.csv` |
| 08 | `1_data_cleaning_merging/08_feature_selection.ipynb` | `data/joined_table.csv` | `data/model_table.csv` |
| 09 | `2_model_creation/09_linear.ipynb` | `data/joined_table.csv` | |
| 10 | `2_model_creation/10_enet.ipynb` | `data/joined_table.csv`, `data/price_history.parquet` (missing) | |

Notebooks use paths relative to their own folder (`../data/...`), so open them
from the folder they live in.

## Folders

- `0_data_collection/`, `1_data_cleaning_merging/`, `2_model_creation/`: the pipeline above.
- `tools/run_eda.py`: writes an automatic HTML EDA report for any CSV or SQLite file.
  Not a pipeline step. Example: `python tools/run_eda.py data/shows.csv -o reports/eda/shows_report.html`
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

## Setup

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
