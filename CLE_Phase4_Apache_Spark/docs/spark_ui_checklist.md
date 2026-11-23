# Spark UI – what to inspect

Run the groupBy lab and keep the Python process waiting at the final prompt. Open **http://localhost:4040** in your browser.

1. **Jobs tab:** find the job triggered by the `grouped.show()` action. Open it.
2. **Stages:** identify the stage boundary around the aggregation. A `groupBy` generally requires data to be redistributed by key, which creates a shuffle.
3. **Tasks:** open the stage and inspect task count and task duration. In local mode, tasks run on local worker threads; they are not separate cluster machines.
4. **Shuffle Read / Shuffle Write:** inspect the stage summary and task metrics. Shuffle write is produced by the upstream stage; shuffle read is consumed by the downstream stage.
5. **SQL tab:** open the query execution and inspect the physical plan. Look for `Exchange` (shuffle boundary) and aggregate operators such as `HashAggregate` / `SortAggregate`.
6. **Compare with explain:** terminal output from `grouped.explain("formatted")` also shows the physical plan.

## Expected concept

`groupBy(key).agg(...)` is a wide transformation because rows with the same key may originate in different partitions. Spark redistributes data by key so the aggregation can combine values correctly. This redistribution is the shuffle.

## Screenshot evidence to save

Save screenshots in this folder:
- `screenshots/01_jobs.png` – groupBy job
- `screenshots/02_stages.png` – stages and stage DAG
- `screenshots/03_tasks.png` – task table and durations
- `screenshots/04_shuffle_metrics.png` – shuffle read/write metrics
- `screenshots/05_sql_physical_plan.png` – Exchange and aggregate operators

Exact stage/task counts and shuffle bytes depend on Spark version, input partitioning, data size, and local machine. Do not expect fixed numbers.
