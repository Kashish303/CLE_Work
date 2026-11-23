"""Create Parquet input files from the included Phase 2 CSV reports using Spark.

This makes the lab self-contained if the Phase 3 Parquet outputs were not generated yet.
"""
from pathlib import Path
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "data" / "phase2_csv_outputs"
PARQUET_DIR = ROOT / "data" / "phase3_parquet"

def main():
    spark = (SparkSession.builder
             .appName("CLE-Phase4-Prepare-Parquet")
             .master("local[*]")
             .config("spark.sql.shuffle.partitions", "4")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    csv_files = sorted(CSV_DIR.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No Phase 2 CSV reports found in {CSV_DIR}")
    for csv_file in csv_files:
        df = spark.read.option("header", True).option("inferSchema", True).csv(str(csv_file))
        output = PARQUET_DIR / csv_file.stem
        df.write.mode("overwrite").parquet(str(output))
        print(f"Created Parquet: {output}")
    print("Parquet preparation complete.")
    print("Stop Spark with spark.stop() when done.")
    spark.stop()

if __name__ == "__main__":
    main()
