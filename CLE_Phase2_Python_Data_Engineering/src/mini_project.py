"""
Mini Project: Data Ingestion Pipeline
=====================================
Fetch  -> Open-Meteo public weather API (no API key needed)
Clean  -> pandas (type casting, null handling, dedupe, derived columns)
Load   -> local SQLite table (upsert, so re-runs never create duplicates)
Extras -> logging (console + rotating file), retries, per-city error isolation,
          scheduled runs via a simple loop.

Setup:
    pip install pandas requests

Usage:
    python mini_project.py                 # run every 15 min (default)
    python mini_project.py --once          # run a single time and exit
    python mini_project.py --interval 5    # run every 5 minutes
"""

import argparse
import logging
import sqlite3
import time
from logging.handlers import RotatingFileHandler

import pandas as pd
import requests

# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
API_URL = "https://api.open-meteo.com/v1/forecast"
DB_PATH = "weather.db"
TABLE_NAME = "weather_hourly"
LOG_FILE = "ingestion.log"

CITIES = {
    "Bhilwara": (25.35, 74.63),
    "Jaipur": (26.91, 75.79),
    "Delhi": (28.61, 77.21),
    "Mumbai": (19.08, 72.88),
}

HOURLY_FIELDS = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m"]
REQUEST_TIMEOUT = 15      # seconds
MAX_RETRIES = 3
BACKOFF_SECONDS = 2       # 2s, 4s, 8s ...


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
def setup_logging() -> logging.Logger:
    logger = logging.getLogger("ingestion")
    logger.setLevel(logging.INFO)
    if logger.handlers:          # avoid duplicate handlers on re-import
        return logger

    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(fmt)

    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3)
    file_handler.setFormatter(fmt)

    logger.addHandler(console)
    logger.addHandler(file_handler)
    return logger


log = setup_logging()


# --------------------------------------------------------------------------- #
# Extract
# --------------------------------------------------------------------------- #
def fetch_city(city: str, lat: float, lon: float) -> dict:
    """Call the API with retries + exponential backoff. Raises on final failure."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(HOURLY_FIELDS),
        "past_days": 1,
        "forecast_days": 1,
        "timezone": "auto",
    }

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            if "hourly" not in payload:
                raise ValueError("Unexpected API response: 'hourly' key missing")
            log.info("Fetched %s (attempt %d)", city, attempt)
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            wait = BACKOFF_SECONDS ** attempt
            log.warning("Fetch failed for %s (attempt %d/%d): %s",
                        city, attempt, MAX_RETRIES, exc)
            if attempt < MAX_RETRIES:
                time.sleep(wait)

    raise RuntimeError(f"All {MAX_RETRIES} attempts failed for {city}") from last_error


# --------------------------------------------------------------------------- #
# Transform
# --------------------------------------------------------------------------- #
def transform(city: str, payload: dict) -> pd.DataFrame:
    """Raw API JSON -> clean, typed DataFrame."""
    df = pd.DataFrame(payload["hourly"])
    rows_in = len(df)

    # Rename to friendlier column names
    df = df.rename(columns={
        "time": "observed_at",
        "temperature_2m": "temp_c",
        "relative_humidity_2m": "humidity_pct",
        "wind_speed_10m": "wind_kmh",
    })

    # Types
    df["observed_at"] = pd.to_datetime(df["observed_at"], errors="coerce")
    for col in ("temp_c", "humidity_pct", "wind_kmh"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Cleaning: drop rows with no timestamp or no temperature, remove duplicates
    df = df.dropna(subset=["observed_at", "temp_c"])
    df = df.drop_duplicates(subset=["observed_at"])

    # Sanity filter: remove physically impossible values
    df = df[df["humidity_pct"].between(0, 100) | df["humidity_pct"].isna()]

    # Derived columns
    df["temp_f"] = (df["temp_c"] * 9 / 5 + 32).round(2)
    df["city"] = city
    df["ingested_at"] = pd.Timestamp.now().floor("s")

    # SQLite has no datetime type -> store as ISO strings
    df["observed_at"] = df["observed_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["ingested_at"] = df["ingested_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

    df = df[["city", "observed_at", "temp_c", "temp_f",
             "humidity_pct", "wind_kmh", "ingested_at"]]

    log.info("Transformed %s: %d rows in -> %d rows out", city, rows_in, len(df))
    return df


# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            city         TEXT NOT NULL,
            observed_at  TEXT NOT NULL,
            temp_c       REAL,
            temp_f       REAL,
            humidity_pct REAL,
            wind_kmh     REAL,
            ingested_at  TEXT,
            PRIMARY KEY (city, observed_at)
        )
    """)
    conn.commit()


def load(df: pd.DataFrame, conn: sqlite3.Connection) -> int:
    """Upsert rows (INSERT OR REPLACE) so re-running never duplicates data."""
    if df.empty:
        log.warning("Nothing to load (empty DataFrame)")
        return 0

    # NaN -> None so SQLite stores NULL
    records = df.astype(object).where(df.notna(), None).values.tolist()
    sql = f"""
        INSERT OR REPLACE INTO {TABLE_NAME}
        (city, observed_at, temp_c, temp_f, humidity_pct, wind_kmh, ingested_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    with conn:  # transaction: commits on success, rolls back on error
        conn.executemany(sql, records)
    return len(records)


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #
def run_pipeline() -> None:
    log.info("=== Pipeline run started ===")
    success, failed, total_rows = 0, 0, 0

    conn = sqlite3.connect(DB_PATH)
    try:
        init_db(conn)
        for city, (lat, lon) in CITIES.items():
            # One city failing must not stop the others
            try:
                payload = fetch_city(city, lat, lon)
                df = transform(city, payload)
                rows = load(df, conn)
                total_rows += rows
                success += 1
                log.info("Loaded %d rows for %s", rows, city)
            except Exception:
                failed += 1
                log.exception("Pipeline failed for city %s", city)
    except sqlite3.Error:
        log.exception("Database error")
    finally:
        conn.close()

    log.info("=== Run finished: %d ok, %d failed, %d rows upserted ===",
             success, failed, total_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Weather data ingestion pipeline")
    parser.add_argument("--once", action="store_true", help="run once and exit")
    parser.add_argument("--interval", type=int, default=15,
                        help="minutes between runs (default: 15)")
    args = parser.parse_args()

    if args.once:
        run_pipeline()
        return

    log.info("Scheduler started: running every %d minute(s). Ctrl+C to stop.",
             args.interval)
    try:
        while True:
            started = time.time()
            run_pipeline()
            sleep_for = max(0, args.interval * 60 - (time.time() - started))
            log.info("Next run in %.0f seconds", sleep_for)
            time.sleep(sleep_for)
    except KeyboardInterrupt:
        log.info("Stopped by user. Bye!")


if __name__ == "__main__":
    main()
