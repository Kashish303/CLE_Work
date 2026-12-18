import time
from src.spark_session import get_spark
from src.olist_io import load_core
from pyspark.sql import functions as F


def timed_count(label, df):
    start = time.perf_counter()
    result = df.count()  # action: forces execution
    elapsed = time.perf_counter() - start
    print(f"{label}: rows={result}, elapsed_seconds={elapsed:.3f}")
    print(f"--- {label} physical plan ---")
    df.explain(mode="formatted")


def main():
    spark = get_spark("Olist_Broadcast_Join_Benchmark")
    try:
        _, items, products = load_core(spark)
        # Disable automatic broadcast for the baseline to make the comparison explicit.
        spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
        regular = items.join(products, "product_id", "inner")
        timed_count("regular_join_no_broadcast", regular)
        optimized = items.join(F.broadcast(products), "product_id", "inner")
        timed_count("broadcast_hinted_join", optimized)
        print("Inspect the Spark UI while running (usually http://localhost:4040).")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
