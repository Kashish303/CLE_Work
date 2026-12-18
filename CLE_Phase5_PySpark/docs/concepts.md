# Phase 5 concept checklist

- **SparkSession:** entry point to Spark SQL/DataFrame functionality.
- **Read/write:** `spark.read.csv/json/parquet`; DataFrame `.write.csv/json/parquet`.
- **DataFrame API:** `select`, `filter`, `withColumn`, `groupBy`, `agg`, `join`, `orderBy`.
- **Window functions:** `Window.partitionBy(...).orderBy(...)`; `row_number`, `rank`, `dense_rank`, `lag`, `lead`, cumulative `sum`, moving `avg`.
- **Built-ins vs UDF:** built-in expressions are visible to Catalyst optimizer and execute in Spark's native engine; Python UDFs add serialization/Python execution overhead and limit optimization. Prefer `pyspark.sql.functions` built-ins. Use UDF only when logic cannot reasonably be expressed with built-ins.
- **Nulls:** `isNull`, `isNotNull`, `dropna`, `fillna`, `coalesce`, `when`.
- **Duplicates:** `dropDuplicates()` or `dropDuplicates([key columns])`; choose business keys deliberately.
- **Schema enforcement:** `StructType` contains `StructField` definitions; applying a schema avoids relying on expensive/inconsistent inference.
- **Broadcast join:** `broadcast(small_df)` hints Spark to distribute a small relation to executors, often avoiding a shuffle of the large side. It is not appropriate if the dimension is too large for executor memory.
- **repartition vs coalesce:** `repartition(n)` performs a shuffle and can increase or decrease partitions; `coalesce(n)` usually reduces partitions with less movement and cannot increase parallelism effectively.
- **Temp views / Spark SQL:** `createOrReplaceTempView` exposes a DataFrame to SQL for the SparkSession.
- **Parquet partitioning:** partition by commonly filtered, moderate-cardinality columns (e.g. year/month); avoid extremely high-cardinality columns.
