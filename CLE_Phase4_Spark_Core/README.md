# Phase 4 - Apache Spark Core

## Objective
1. Set up Spark (locally, or on Databricks Community Edition).
2. Load the Phase 3 Parquet file into a Spark DataFrame and run basic transformations.
3. Use the Spark UI to inspect a groupBy job: stages, tasks, and shuffle read/write.

## Project structure
```
CLE_Phase4_Spark_Core/
|-- src/spark_basics.py
|-- data/source/cleaned_api_posts.parquet   <- Phase 3 Parquet file
|-- data/output/spark/                       <- results are saved here
|-- requirements.txt
|-- README.md
```

## Setup (local PySpark)
Spark needs Java 17 or 21 installed (`java -version` to check).
```bash
pip install -r requirements.txt
```
Alternative: use Databricks Community Edition, upload the Parquet file, and run the same transformations in a notebook.

## Run (from the project root)
```bash
python src/spark_basics.py             # run and save outputs
python src/spark_basics.py --keep-ui   # keep the Spark UI open at http://localhost:4040
```
With `--keep-ui`, open http://localhost:4040 in a browser while the script waits, then look at the **Jobs** and **Stages** tabs (and the **SQL / DataFrame** tab for the query plan). Press Enter in the terminal to stop Spark.

## What the script does
| Step | Spark concept |
|---|---|
| Read Parquet into a DataFrame | `spark.read.parquet` (schema is read, no data processed yet) |
| `select`, `filter`, `withColumn` | Narrow transformations - lazy, nothing runs yet |
| `count()` | Action - triggers a job |
| `groupBy("user_id").agg(...)`, `orderBy` | Wide transformations - cause shuffles |
| `explain(mode="formatted")` | Catalyst query plan; each `Exchange` is a shuffle |
| `cache()` then `count()` twice | Caching: the second action reads from memory |
| Spark UI REST API | Reads jobs, stages, tasks, and shuffle read/write |

Settings used for a readable demo: `local[*]`, `spark.sql.shuffle.partitions = 4` (default is 200), and adaptive query execution off.

## Output files (`data/output/spark/`)
- `posts_per_user.csv`: result of the groupBy (posts count and average title/body length per user).
- `explain_plan.txt`: the physical plan, with `Exchange hashpartitioning` (groupBy) and `Exchange rangepartitioning` (orderBy).
- `spark_ui_summary.md`: jobs, stages, task counts, and shuffle read/write from the Spark UI.

## Notes
- The Phase 3 file has only 100 rows, so the shuffle sizes are tiny (fractions of a KB). The shape of the jobs is what matters: more than one stage appears because a shuffle splits the work into stages, and each stage runs one task per partition.
- Timings depend on the machine and include JVM startup and warm-up.
- For your submission, take a screenshot of the Spark UI (Jobs and Stages pages) using `--keep-ui`.
