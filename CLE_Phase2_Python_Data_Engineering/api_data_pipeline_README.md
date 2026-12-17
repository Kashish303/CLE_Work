# Task 2 — Public REST API Data Pipeline

## Objective
Pull records from a public REST API, clean them with Pandas, and store the result as CSV and Parquet.

## API selected
JSONPlaceholder Posts endpoint:

`https://jsonplaceholder.typicode.com/posts`

This is a free fake REST API for testing and learning. Its `/posts` endpoint returns a JSON array of post records with `userId`, `id`, `title`, and `body` fields.

## Pipeline steps
1. Send an HTTP GET request using `requests`, with a 30-second timeout.
2. Check HTTP errors using `raise_for_status()`.
3. Parse the JSON response into a Pandas DataFrame.
4. Validate that the required fields exist.
5. Rename columns to snake_case.
6. Convert IDs to numeric types.
7. Trim text and normalize repeated spaces/newlines.
8. Remove rows with missing required values.
9. Remove duplicate post IDs and sort the data.
10. Save the cleaned DataFrame as CSV and Parquet.

## Setup
Open a terminal in the project root and run:

```bash
pip install -r requirements.txt
```

## Execute

```bash
python src/api_data_pipeline.py
```

## Output files
The script creates these files automatically:

- `data/output/api_data/cleaned_api_posts.csv`
- `data/output/api_data/cleaned_api_posts.parquet`

The output folder is created automatically if it does not exist.

## Notes
- No API key is required.
- The API returns sample/test data, not live business or news data.
- Parquet writing uses `pyarrow`, included in `requirements.txt`.
