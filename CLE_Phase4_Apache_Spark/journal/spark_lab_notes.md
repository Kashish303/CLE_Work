# CLE Phase 4 – Spark Lab Journal

**Dataset:** Phase 3 Parquet outputs (monthly revenue and category/customer reports).

**Transformations practised:**
- Read Parquet into a Spark DataFrame.
- Inspected schema with `printSchema()` and records with `show()`.
- Applied `select`, `filter`, and `withColumn`.
- Used `groupBy` with `count`, `sum`, and `avg`, followed by `orderBy`.

**Spark UI observations (fill after running):**
- Spark UI URL: http://localhost:4040
- Job ID: ____________________
- Number of stages: ____________________
- Number of tasks in aggregation stage: ____________________
- Shuffle write: ____________________
- Shuffle read: ____________________
- Physical plan operators noticed: ____________________

**My understanding:** A groupBy can cause a shuffle because records with the same grouping key need to be brought together across partitions. The Spark UI helps trace the job into stages and tasks and inspect shuffle metrics.

**Evidence:** Add screenshots to the `screenshots/` folder after the practical.
