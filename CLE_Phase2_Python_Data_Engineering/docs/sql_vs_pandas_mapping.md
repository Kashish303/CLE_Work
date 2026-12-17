# Phase 2 – Rebuilding Phase 1 SQL Queries with Pandas

## Objective
Rebuild five selected Phase 1 Olist SQL queries as Pandas operations on the same original Olist dataset, then compare the Pandas outputs with the corresponding MySQL query outputs.

## Selected queries and Pandas equivalents

| Phase 1 query | SQL concept | Pandas implementation |
|---|---|---|
| Q2 – Each customer's third order | `ROW_NUMBER()` with `PARTITION BY` | Sort rows, then `groupby().cumcount() + 1`; filter order number 3 |
| Q4 – Top three products by category revenue | `JOIN`, aggregation, `DENSE_RANK()` | `merge()`, `groupby().sum()`, `groupby().rank(method="dense")` |
| Q5 – Previous order for each customer | `LAG()` | `groupby().shift(1)` after sorting |
| Q7 – Monthly revenue and running total | Grouping and cumulative `SUM() OVER` | `groupby().sum()` followed by `cumsum()` |
| Q9 – Month-over-month revenue growth | `LAG()` and percentage calculation | Monthly `groupby().sum()`, `shift(1)`, percentage calculation |

## Input files
Place these original Olist CSV files in `data/source/`:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`

Only these three source files are needed for the five selected questions.

## Run the Pandas implementation

From the project root:

```bash
python src/pandas_sql_comparison.py
```

The script creates five Pandas result CSVs in `data/output/pandas_reports/`.

## Compare with MySQL results

Run the five selected queries from `sql/olist_5_selected_window_queries.sql` in MySQL. Export each query result as CSV into `data/sql_results/` with these exact filenames:

- `q2_third_order.csv`
- `q4_top3_products_by_category.csv`
- `q5_previous_order.csv`
- `q7_monthly_running_revenue.csv`
- `q9_month_over_month_growth.csv`

Run the Python script again. It compares the SQL exports with the Pandas outputs and writes `data/output/pandas_reports/sql_vs_pandas_comparison.csv`.

`MATCH` means the compared result rows and values agree (with a small numeric tolerance). `MISMATCH` means they differ. `SQL_RESULT_MISSING` means the corresponding MySQL result has not yet been exported, so that query could not yet be compared.

## Important
The script does not fabricate SQL results. A real SQL-vs-Pandas comparison requires exporting the actual results produced by MySQL on the same Olist data. Keep the original dataset unchanged between the two runs.
