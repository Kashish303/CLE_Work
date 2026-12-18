# CLE Phase 5 — PySpark Hands-On (Olist)

This project implements the 10 supplied Olist window-function SQL questions twice: with the PySpark DataFrame API and with Spark SQL. It also includes dataset profiling/cleaning, partitioned Parquet output, a broadcast-join benchmark, and a fact/dimension-style ETL pipeline.

## 1. Expected input files

Put the original Kaggle Olist CSV files in `data/source/` using these exact names:

- `olist_orders_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_geolocation_dataset.csv`
- `product_category_name_translation.csv`

The 10 query exercise only needs orders, order items and products. The ETL mini-project additionally uses customers and sellers. The profiling script can profile any CSV path, including a 1M+ row dataset such as NYC Taxi.

## 2. Windows PowerShell setup

Run from this project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If activation is blocked, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` for the current terminal. Java must be installed and `JAVA_HOME` must point to a compatible JDK. Verify with `java -version` and `python -c "import pyspark; print(pyspark.__version__)"`.

## 3. Run all 10 questions in both styles

```powershell
python -m src.run_queries --mode both
```

Choose one implementation:

```powershell
python -m src.run_queries --mode dataframe
python -m src.run_queries --mode sql
```

Results are written under `data/output/queries/dataframe/` and `data/output/queries/spark_sql/` as Parquet folders (one folder per question). The SQL statements are also documented in `sql/olist_10_questions.sql`.

## 4. Profile, clean and partition a 1M+ row CSV

Example using a NYC Taxi CSV (download it yourself and supply its path):

```powershell
python -m src.large_dataset --input data/source/yellow_tripdata_2024-01.csv --output data/output/nyc_taxi --date-column tpep_pickup_datetime
```

The script reports row count, schema, null counts and numeric summaries; removes exact duplicate rows; drops rows with an invalid/missing selected date; and writes Parquet partitioned by `pickup_year` and `pickup_month`. Change the date-column argument for another file, e.g. `lpep_pickup_datetime`.

## 5. Broadcast join experiment

```powershell
python -m src.broadcast_benchmark
```

It compares a regular join with a broadcast-hinted join using the Olist product dimension. It prints elapsed action time and physical plans. Check the Spark UI (normally `http://localhost:4040`) while the application is running. Timings depend on machine, data size, caching, Spark version and configuration; do not assume broadcast is always faster. For a meaningful experiment, inspect whether the plan contains `BroadcastHashJoin` and whether the regular join uses a shuffle-based strategy.

## 6. Mini-project: Olist fact/dimension ETL

```powershell
python -m src.olist_etl
```

Outputs:

- `data/output/warehouse/dim_customers` — customer dimension
- `data/output/warehouse/dim_products` — product dimension
- `data/output/warehouse/dim_sellers` — seller dimension
- `data/output/warehouse/fact_order_items` — item-level fact table, partitioned by purchase year/month
- `data/output/warehouse/fact_monthly_sales` — monthly delivered sales aggregate

All outputs are Parquet. The pipeline uses explicit schemas for core tables, null/duplicate handling, built-in Spark expressions, joins, aggregations and partitioned writes.

## 7. Important notes

- This project is authored for the original Olist schema and lowercase status value `delivered`.
- Revenue in the supplied questions is `SUM(order_items.price)`. It excludes `freight_value` and payment values, matching your SQL questions.
- Q4 ranks all item revenue by product/category; Q7 and Q9 filter delivered orders, exactly as the supplied SQL does.
- The Q4 `DENSE_RANK <= 3` condition can return more than three products per category when there are ties.
- The scripts are project code, not proof of execution. Install dependencies, add the CSVs, run each command and inspect generated output before submitting. Large CSV processing may require sufficient RAM/disk.
