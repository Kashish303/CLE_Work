"""
Task 2: Public REST API -> Pandas cleaning -> CSV and Parquet.

API: JSONPlaceholder (GET https://jsonplaceholder.typicode.com/posts)
Run from this project's root:
    python src/api_data_pipeline.py

Install:
    pip install -r requirements.txt
"""

from pathlib import Path
import logging
import sys

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "api_data"
API_URL = "https://jsonplaceholder.typicode.com/posts"
CSV_FILE = OUTPUT_DIR / "cleaned_api_posts.csv"
PARQUET_FILE = OUTPUT_DIR / "cleaned_api_posts.parquet"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def fetch_data() -> pd.DataFrame:
    """Call the public REST API and convert its JSON list to a DataFrame."""
    logger.info("Requesting API: %s", API_URL)
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()

    records = response.json()
    if not isinstance(records, list):
        raise ValueError("Expected a JSON array from the API.")

    if not records:
        raise ValueError("The API returned an empty dataset.")

    df = pd.DataFrame(records)
    logger.info("Fetched %d records.", len(df))
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate fields, normalize text, fix types and remove invalid duplicates."""
    required = ["userId", "id", "title", "body"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required API fields: {missing}")

    clean = df[required].copy()
    clean = clean.rename(
        columns={"userId": "user_id", "id": "post_id"}
    )

    # Convert IDs to numeric values; invalid values become missing.
    clean["user_id"] = pd.to_numeric(clean["user_id"], errors="coerce")
    clean["post_id"] = pd.to_numeric(clean["post_id"], errors="coerce")

    # Standardize text by trimming ends and replacing repeated whitespace/newlines.
    for column in ["title", "body"]:
        clean[column] = (
            clean[column]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .replace("", pd.NA)
        )

    # Remove records missing any required field.
    clean = clean.dropna(
        subset=["user_id", "post_id", "title", "body"]
    )

    clean["user_id"] = clean["user_id"].astype("int64")
    clean["post_id"] = clean["post_id"].astype("int64")

    # Keep only one record for each post ID.
    clean = clean.drop_duplicates(subset=["post_id"], keep="first")

    # Stable, predictable output order.
    clean = clean.sort_values("post_id").reset_index(drop=True)

    logger.info("Remaining records after cleaning: %d", len(clean))
    return clean


def save_data(df: pd.DataFrame) -> None:
    """Save cleaned data in both CSV and Parquet formats."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(CSV_FILE, index=False, encoding="utf-8")
    logger.info("CSV saved: %s", CSV_FILE)

    # Parquet requires pyarrow or fastparquet; pyarrow is in requirements.txt.
    df.to_parquet(PARQUET_FILE, index=False, engine="pyarrow")
    logger.info("Parquet saved: %s", PARQUET_FILE)


def main() -> int:
    try:
        raw_df = fetch_data()
        cleaned_df = clean_data(raw_df)
        save_data(cleaned_df)

        print("\\nPIPELINE COMPLETED")
        print(f"Rows fetched: {len(raw_df)}")
        print(f"Rows after cleaning: {len(cleaned_df)}")
        print(f"CSV: {CSV_FILE}")
        print(f"Parquet: {PARQUET_FILE}")
        print("\\nCleaned data preview:")
        print(cleaned_df.head().to_string(index=False))
        return 0

    except requests.RequestException as error:
        logger.exception("API/network error: %s", error)
        return 1
    except (ValueError, TypeError, KeyError) as error:
        logger.exception("Data pipeline error: %s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
