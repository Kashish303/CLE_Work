# Task 3 — Convert the API pipeline into a CLI using argparse

This task upgrades `src/api_data_pipeline.py` into a command-line tool.

## What is argparse?
`argparse` is Python's built-in library for reading command-line arguments. It lets users provide options such as input file paths, output directories, URLs, and timeout values without editing the Python source code.

## CLI arguments

| Argument | Meaning | Default |
|---|---|---|
| `-i`, `--input` | Local JSON input file. If omitted, fetches from the API. | API mode |
| `-o`, `--output` | Output directory for CSV and Parquet. | `data/output/api_data` |
| `--api-url` | API endpoint used in API mode. | JSONPlaceholder posts |
| `--timeout` | HTTP timeout in seconds. | `30` |
| `-h`, `--help` | Display usage instructions. | — |

## Install dependencies

```bash
pip install -r requirements.txt
```

## Example 1: Fetch from the public API

Run from the project root:

```bash
python src/api_data_pipeline.py --output data/output/api_data
```

## Example 2: Read a local JSON file

```bash
python src/api_data_pipeline.py --input data/source/posts.json --output data/output/from_file
```

The local JSON file should contain a JSON array with `userId`, `id`, `title`, and `body` fields, like the JSONPlaceholder posts response.

## Example 3: Change API URL and timeout

```bash
python src/api_data_pipeline.py --api-url https://jsonplaceholder.typicode.com/posts --timeout 60 --output reports/api
```

## Example 4: See help

```bash
python src/api_data_pipeline.py --help
```

## Output

The selected output directory is created automatically and receives:

- `cleaned_api_posts.csv`
- `cleaned_api_posts.parquet`

## Concepts demonstrated

- `argparse.ArgumentParser()` creates the CLI parser.
- `add_argument()` defines each command-line option.
- `parse_args()` reads values entered by the user.
- `Path` handles filesystem paths.
- The same pipeline can work with API data or a local JSON input file.
