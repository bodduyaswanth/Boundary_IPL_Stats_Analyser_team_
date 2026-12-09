# Boundary — IPL Stats Analyser

A colourful Streamlit dashboard inspired by the supplied IPL Stats Analyser brief. Create an account or sign in, filter matches by season and team, inspect team wins, venue distribution, season trends and recent fixtures, or upload a compatible CSV.

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder and run `python -m venv .venv`.
3. Activate it (`.venv\Scripts\activate` on Windows, or `source .venv/bin/activate` on macOS/Linux).
4. Install packages with `pip install -r requirements.txt`.
5. Start the app with `streamlit run app.py`.

The registration form creates `users.json` in this folder. Passwords are stored as salted PBKDF2 hashes. This lightweight local demo has no SQL database and is intended for learning/local use; do not expose its account file to the public internet.

## Uploading data

Upload a CSV with these columns: `season`, `team1`, `team2`, `winner`, `venue`, and `date`. Dates should sort chronologically (ISO format such as `2025-04-01` is recommended). The included `data/matches.csv` is a small illustrative dataset, not a complete official IPL record.

## Features

- Overview charts and CSV download of the filtered matches
- Team win % table
- Head-to-head comparison
- Top run-scorers and best economy bowlers (upload a ball-by-ball CSV with `match_id`, `batter`, `bowler`, `batsman_runs`, `total_runs`; optional `extras_type`, `dismissal_kind`, `batting_team`, `bowling_team`). To filter players by season, the matches CSV needs an `id` or `match_id` column; the sample has none.
- Match winner predictor (scikit-learn logistic regression)

## Project files

- `app.py` — authentication and dashboard
- `analysis.py` — statistics and prediction functions
- `data/matches.csv` — sample match data
- `requirements.txt` — Python dependencies
