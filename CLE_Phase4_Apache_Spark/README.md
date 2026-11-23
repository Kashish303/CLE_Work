# CLE Phase 4 – Apache Spark Hands-on

This folder covers the three roadmap activities:
1. Install/run Spark locally and verify the environment.
2. Load the Phase 3 Parquet data into a Spark DataFrame and perform basic transformations.
3. Trigger a `groupBy` job and inspect Jobs, Stages, Tasks, Shuffle Read/Write, and the physical plan in Spark UI.

## Your existing setup

You previously got local PySpark running on Windows, with Python 3.13.5, Java 25, and PySpark 4.3.0. If that environment is still available, first verify it rather than reinstalling everything:

```powershell
python src/check_spark_environment.py
```

If PySpark is not installed in the active environment:

```powershell
python -m pip install -r requirements.txt
```

Make sure `java -version` works in the same terminal. If Java is not found, configure `JAVA_HOME` to your installed JDK and add `%JAVA_HOME%\bin` to PATH, then reopen the terminal.

## Step 1 – Prepare Phase 3 Parquet files

If you already generated Parquet files in the Phase 3 project, copy the dataset folders into `data/phase3_parquet/`.

If you did not generate them earlier, this project includes the five Phase 2 CSV outputs and a Spark-based preparation script. Run:

```powershell
python src/prepare_parquet_with_spark.py
```

This creates Parquet datasets under `data/phase3_parquet/` using Spark itself. This is a reproducible fallback that produces the Phase 3 Parquet inputs needed for this lab.

## Step 2 – Load Parquet and perform transformations

```powershell
python src/spark_dataframe_lab.py
```

The script:
- starts a local Spark session,
- loads a Parquet DataFrame,
- prints schema and sample rows,
- demonstrates select, filter and withColumn,
- runs groupBy + count + sum + average + orderBy,
- triggers an action so a Spark job appears in the UI.

## Step 3 – Inspect Spark UI

While the script is waiting at the final prompt, open:

**http://localhost:4040**

Inspect:
- Jobs tab – find the groupBy job created by `grouped.show()`.
- Stages tab – inspect the stage DAG and stage details.
- Tasks – inspect task count and task duration.
- Shuffle Read / Shuffle Write – inspect stage summary and task metrics.
- SQL tab – inspect the physical plan for `Exchange` and aggregation operators.

Use `docs/spark_ui_checklist.md` for the detailed checklist. Save your own screenshots under `screenshots/`.

## Important notes

- Spark UI is available only while the Spark application is running; keep the terminal open at the prompt.
- If port 4040 is occupied, stop the other Spark application or change `spark.ui.port` in the script (e.g. 4041).
- The script disables Adaptive Query Execution for this small teaching example so the shuffle plan is easier to inspect. This is a learning configuration, not a general production recommendation.
- Exact job IDs, stage counts, task counts and shuffle byte values are runtime-dependent. Record the values shown on your own Spark UI; they are intentionally not fabricated in this folder.
- Local mode uses your computer; it is not a multi-node cluster.
