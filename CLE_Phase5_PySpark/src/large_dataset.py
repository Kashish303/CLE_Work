import argparse
from pathlib import Path
from pyspark.sql import functions as F
from src.spark_session import get_spark


def main():
    ap = argparse.ArgumentParser(description="Profile, clean and partition a large CSV as Parquet.")
    ap.add_argument("--input", required=True, help="Path to a 1M+ row CSV, e.g. NYC Taxi")
    ap.add_argument("--output", default="data/output/large_dataset")
    ap.add_argument("--date-column", default="tpep_pickup_datetime")
    args = ap.parse_args()
    spark = get_spark("Large_Dataset_Profile_Clean_Partition")
    try:
        df = spark.read.option("header", True).option("inferSchema", True).option("mode", "PERMISSIVE").csv(args.input)
        print("=== SCHEMA / DTYPES ===")
        df.printSchema()
        print("=== ROW COUNT ===")
        print(df.count())
        print("=== NULL COUNTS ===")
        df.select([F.sum(F.col(c).isNull().cast("long")).alias(c) for c in df.columns]).show(truncate=False)
        print("=== NUMERIC DISTRIBUTIONS ===")
        numeric = [f.name for f in df.schema.fields if f.dataType.simpleString() in ("int", "bigint", "double", "float", "long")]
        if numeric:
            df.select(numeric).summary("count", "mean", "stddev", "min", "25%", "50%", "75%", "max").show(truncate=False)
        if args.date_column not in df.columns:
            raise ValueError(f"Date column '{args.date_column}' not found. Available columns: {df.columns}")
        cleaned = (df.dropDuplicates()
            .withColumn("_parsed_date", F.to_timestamp(F.col(args.date_column)))
            .filter(F.col("_parsed_date").isNotNull())
            .withColumn("pickup_year", F.year("_parsed_date"))
            .withColumn("pickup_month", F.month("_parsed_date")))
        print("=== CLEANED ROW COUNT ===")
        print(cleaned.count())
        (cleaned.drop("_parsed_date").write.mode("overwrite")
            .partitionBy("pickup_year", "pickup_month").parquet(args.output))
        print(f"Partitioned Parquet written to: {args.output}")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
