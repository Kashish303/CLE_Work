"""
CLI data pipeline: fetch JSONPlaceholder posts or read a local JSON file,
clean the records with Pandas, and write CSV + Parquet outputs.

Install dependencies:
    pip install -r requirements.txt

Fetch from the public API:
    python src/api_data_pipeline.py --output data/output/api_data

Read a previously downloaded JSON file:
    python src/api_data_pipeline.py --input data/source/posts.json --output data/output/api_data

Show all options:
    python src/api_data_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
import requests


API_URL = "https://jsonplaceholder.typicode.com/posts"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def parse_arguments():
    """Define and parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Fetch JSONPlaceholder posts (or read a local JSON file), "
            "clean the data, and save CSV and Parquet files."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=None,
        help=(
            "Path to a local JSON input file. If omitted, data is fetched "
            "from the JSONPlaceholder REST API."
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("data/output/api_data"),
        help="Output directory where the cleaned CSV and Parquet files are saved.",
    )
    parser.add_argument(
        "--api-url",
        default=API_URL,
        help="Public REST API URL used when --input is not provided.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="HTTP request timeout in seconds.",
    )
    return parser.parse_args()


def fetch_api_data(api_url: str, timeout: int) -> pd.DataFrame:
    """Fetch JSON records from the REST API."""
    logger.info("Fetching data from %s", api_url)
    response = requests.get(api_url, timeout=timeout)
    response.raise_for_status()
    records = response.json()

    if not isinstance(records, list):
        raise ValueError("Expected the API response to be a JSON array.")
    if not records:
        raise ValueError("The API returned an empty dataset.")

    return pd.DataFrame(records)


def read_input_json(input_path: Path) -> pd.DataFrame:
    """Read records from a local JSON file."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")
    if not input_path.is_file():
        raise ValueError(f"Input path is not a file: {input_path}")

    logger.info("Reading local JSON file: %s", input_path)
    df = pd.read_json(input_path)

    if df.empty:
        raise ValueError("The input JSON file contains no records.")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate fields, normalize text, fix types and remove duplicates."""
    required = ["userId", "id", "title", "body"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    clean = df[required].copy().rename(
        columns={"userId": "user_id", "id": "post_id"}
    )

    clean["user_id"] = pd.to_numeric(clean["user_id"], errors="coerce")
    clean["post_id"] = pd.to_numeric(clean["post_id"], errors="coerce")

    for column in ["title", "body"]:
        clean[column] = (
            clean[column]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .replace("", pd.NA)
        )

    clean = clean.dropna(subset=["user_id", "post_id", "title", "body"])
    clean["user_id"] = clean["user_id"].astype("int64")
    clean["post_id"] = clean["post_id"].astype("int64")
    clean = clean.drop_duplicates(subset=["post_id"], keep="first")
    clean = clean.sort_values("post_id").reset_index(drop=True)

    return clean


def save_outputs(df: pd.DataFrame, output_dir: Path) -> tuple[Path, Path]:
    """Create the output directory and write CSV and Parquet files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "cleaned_api_posts.csv"
    parquet_path = output_dir / "cleaned_api_posts.parquet"

    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(parquet_path, index=False, engine="pyarrow")

    return csv_path, parquet_path


def main() -> int:
    args = parse_arguments()

    try:
        if args.timeout <= 0:
            raise ValueError("--timeout must be a positive integer.")

        if args.input:
            raw_df = read_input_json(args.input)
            source_description = str(args.input)
        else:
            raw_df = fetch_api_data(args.api_url, args.timeout)
            source_description = args.api_url

        cleaned_df = clean_data(raw_df)
        csv_path, parquet_path = save_outputs(cleaned_df, args.output)

        print("\nPipeline completed successfully.")
        print(f"Input source: {source_description}")
        print(f"Rows read: {len(raw_df)}")
        print(f"Rows after cleaning: {len(cleaned_df)}")
        print(f"CSV saved: {csv_path.resolve()}")
        print(f"Parquet saved: {parquet_path.resolve()}")
        print("\nPreview:")
        print(cleaned_df.head().to_string(index=False))
        return 0

    except requests.RequestException as error:
        logger.error("API/network error: %s", error)
        return 1
    except (OSError, ValueError, TypeError, KeyError, ImportError) as error:
        logger.error("Pipeline error: %s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
