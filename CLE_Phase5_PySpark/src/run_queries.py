import argparse
from pathlib import Path
from src.spark_session import get_spark
from src.olist_io import load_core
from src.query_implementations import dataframe_queries, register_views, spark_sql_queries


def main():
    parser = argparse.ArgumentParser(description="Run all 10 Olist window queries using DataFrame API and/or Spark SQL.")
    parser.add_argument("--mode", choices=["both", "dataframe", "sql"], default="both")
    parser.add_argument("--input-dir", default="data/source")
    parser.add_argument("--output-dir", default="data/output/queries")
    args = parser.parse_args()
    spark = get_spark("Olist_10_Window_Queries")
    try:
        orders, items, products = load_core(spark, args.input_dir)
        runs = {}
        if args.mode in ("both", "dataframe"):
            runs["dataframe"] = dataframe_queries(orders, items, products)
        if args.mode in ("both", "sql"):
            register_views(orders, items, products)
            runs["spark_sql"] = spark_sql_queries(spark)
        for method, results in runs.items():
            for query_name, df in results.items():
                out = Path(args.output_dir) / method / query_name
                df.write.mode("overwrite").parquet(str(out))
                print(f"Saved {method}/{query_name}: {out}")
        print("All requested query jobs completed.")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
