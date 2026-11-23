"""Load Phase 3 Parquet into Spark and run transformations that create a shuffle."""
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, sum as spark_sum, avg, desc

ROOT = Path(__file__).resolve().parents[1]
PARQUET_DIR = ROOT / "data" / "phase3_parquet"

def main():
    spark = (SparkSession.builder
             .appName("CLE-Phase4-Parquet-Transformations-and-Spark-UI")
             .master("local[*]")
             .config("spark.ui.enabled", "true")
             .config("spark.ui.port", "4040")
             .config("spark.sql.shuffle.partitions", "4")
             .config("spark.sql.adaptive.enabled", "false")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    print("\\n=== Spark session ===")
    print("Spark version:", spark.version)
    print("Spark UI:", spark.sparkContext.uiWebUrl)

    parquet_files = sorted(p for p in PARQUET_DIR.iterdir() if p.is_dir()) if PARQUET_DIR.exists() else []
    if not parquet_files:
        raise FileNotFoundError(
            f"No Parquet datasets found in {PARQUET_DIR}. "
            "First run: python src/prepare_parquet_with_spark.py"
        )

    # Read one Parquet report to demonstrate schema, preview and basic transformations.
    selected = next((p for p in parquet_files if "03_revenue_by_category" in p.name), parquet_files[0])
    df = spark.read.parquet(str(selected))
    print(f"\\n=== Loaded Parquet: {selected.name} ===")
    df.printSchema()
    df.show(10, truncate=False)

    print("\\n=== Basic transformations ===")
    print("1) select")
    df.select(*df.columns).show(5, truncate=False)

    print("2) filter (numeric columns only where available)")
    numeric_cols = [field.name for field in df.schema.fields
                    if field.dataType.simpleString().startswith(("int", "bigint", "double", "float", "decimal"))]
    if numeric_cols:
        metric = numeric_cols[-1]
        df.filter(col(metric).isNotNull()).show(5, truncate=False)
    else:
        df.dropna().show(5, truncate=False)

    print("3) withColumn")
    if numeric_cols:
        metric = numeric_cols[-1]
        df.withColumn(f"{metric}_plus_1", col(metric) + 1).show(5, truncate=False)

    # Pick a useful dataset for groupBy and force a shuffle via a real action.
    # The monthly revenue report has a string grouping key and numeric revenue.
    monthly = next((p for p in parquet_files if "05_monthly_revenue" in p.name), None)
    if monthly:
        group_df = spark.read.parquet(str(monthly))
        key = "sales_month"
        value = "revenue"
    else:
        group_df = df
        key = df.columns[0]
        value = numeric_cols[-1] if numeric_cols else None

    print("\\n=== GROUP BY operation (inspect this job in Spark UI) ===")
    group_df.printSchema()
    if value:
        grouped = (group_df.groupBy(key)
                   .agg(count("*").alias("record_count"),
                        spark_sum(col(value)).alias("total_value"),
                        avg(col(value)).alias("average_value"))
                   .orderBy(desc("total_value")))
    else:
        grouped = group_df.groupBy(key).count()
    grouped.explain("formatted")
    grouped.show(100, truncate=False)  # action: submits the Spark job

    print("\\n=== Spark UI inspection ===")
    print("Keep this process running while opening http://localhost:4040")
    print("Inspect Jobs -> job for GROUP BY -> Stages -> Tasks and Shuffle Read/Write.")
    input("After inspecting the Spark UI, press Enter here to stop Spark...")
    spark.stop()

if __name__ == "__main__":
    main()
