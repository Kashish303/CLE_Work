"""Rebuild five Olist SQL window-function queries with Pandas and compare outputs.

Expected source CSVs in data/source/:
  olist_orders_dataset.csv
  olist_order_items_dataset.csv
  olist_products_dataset.csv

To compare against MySQL, export each selected SQL query result as a CSV into
 data/sql_results/ using the filenames listed in SQL_RESULT_FILES below.
Run from any working directory: python src/pandas_sql_comparison.py
"""
from pathlib import Path
import sys
import pandas as pd
from pandas.testing import assert_frame_equal

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_ROOT / "data" / "source"
PANDAS_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "pandas_reports"
SQL_RESULTS_DIR = PROJECT_ROOT / "data" / "sql_results"

SQL_RESULT_FILES = {
    "q2_third_order": "q2_third_order.csv",
    "q4_top3_products_by_category": "q4_top3_products_by_category.csv",
    "q5_previous_order": "q5_previous_order.csv",
    "q7_monthly_running_revenue": "q7_monthly_running_revenue.csv",
    "q9_month_over_month_growth": "q9_month_over_month_growth.csv",
}


def read_source_csv(filename, required_columns):
    path = SOURCE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Put the original Olist CSV file in data/source/."
        )
    df = pd.read_csv(path)
    missing = sorted(set(required_columns) - set(df.columns))
    if missing:
        raise ValueError(f"{filename} is missing required columns: {missing}")
    return df


def load_data():
    orders = read_source_csv(
        "olist_orders_dataset.csv",
        ["customer_id", "order_id", "order_purchase_timestamp", "order_status"],
    )
    items = read_source_csv(
        "olist_order_items_dataset.csv", ["order_id", "product_id", "price"]
    )
    products = read_source_csv(
        "olist_products_dataset.csv", ["product_id", "product_category_name"]
    )
    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"], errors="coerce"
    )
    items["price"] = pd.to_numeric(items["price"], errors="coerce")
    return orders, items, products


# Q2: ROW_NUMBER() PARTITION BY customer_id; keep each customer's third order.
def q2_third_order(orders):
    result = orders.copy()
    result = result.sort_values(
        ["customer_id", "order_purchase_timestamp", "order_id"]
    )
    result["order_number"] = result.groupby("customer_id").cumcount() + 1
    result = result.loc[result["order_number"] == 3, [
        "customer_id", "order_id", "order_purchase_timestamp", "order_status"
    ]]
    return result.sort_values("customer_id").reset_index(drop=True)


# Q4: JOIN items to products, aggregate product revenue, then DENSE_RANK by category.
def q4_top3_products_by_category(items, products):
    merged = items.merge(
        products[["product_id", "product_category_name"]],
        on="product_id", how="inner", validate="many_to_one"
    )
    revenue = (
        merged.groupby(["product_category_name", "product_id"], dropna=False,
                       as_index=False)["price"]
        .sum()
        .rename(columns={"price": "total_item_revenue"})
    )
    revenue["category_rank"] = revenue.groupby(
        "product_category_name", dropna=False
    )["total_item_revenue"].rank(method="dense", ascending=False).astype("int64")
    result = revenue.loc[revenue["category_rank"] <= 3]
    return result.sort_values(
        ["product_category_name", "category_rank", "product_id"],
        na_position="last"
    ).reset_index(drop=True)


# Q5: LAG(order_purchase_timestamp) within each customer's ordered history.
def q5_previous_order(orders):
    result = orders.sort_values(
        ["customer_id", "order_purchase_timestamp", "order_id"]
    ).copy()
    result["previous_order_timestamp"] = result.groupby(
        "customer_id"
    )["order_purchase_timestamp"].shift(1)
    return result[[
        "customer_id", "order_id", "order_purchase_timestamp",
        "previous_order_timestamp"
    ]].reset_index(drop=True)


def delivered_monthly_revenue(orders, items):
    delivered = orders.loc[
        orders["order_status"].eq("delivered"),
        ["order_id", "order_purchase_timestamp"]
    ]
    joined = delivered.merge(items[["order_id", "price"]], on="order_id", how="inner")
    joined["sales_month"] = joined["order_purchase_timestamp"].dt.strftime("%Y-%m")
    return (
        joined.groupby("sales_month", as_index=False)["price"]
        .sum()
        .rename(columns={"price": "monthly_revenue"})
        .sort_values("sales_month")
        .reset_index(drop=True)
    )


# Q7: monthly delivered item revenue plus cumulative SUM() window.
def q7_monthly_running_revenue(orders, items):
    result = delivered_monthly_revenue(orders, items)
    result["running_revenue"] = result["monthly_revenue"].cumsum()
    return result


# Q9: LAG(monthly_revenue), then month-over-month percentage growth.
def q9_month_over_month_growth(orders, items):
    result = delivered_monthly_revenue(orders, items)
    result["previous_month_revenue"] = result["monthly_revenue"].shift(1)
    denominator = result["previous_month_revenue"].where(
        result["previous_month_revenue"] != 0
    )
    result["mom_growth_percentage"] = (
        100.0 * (result["monthly_revenue"] - result["previous_month_revenue"])
        / denominator
    ).round(2)
    return result


def normalize_for_comparison(df, columns):
    df = df.loc[:, columns].copy()
    for col in df.columns:
        if "timestamp" in col or col.endswith("_date"):
            df[col] = pd.to_datetime(df[col], errors="coerce")
        elif col in {"total_item_revenue", "monthly_revenue", "running_revenue",
                     "previous_month_revenue", "mom_growth_percentage"}:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(6)
        elif col in {"category_rank"}:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
        else:
            df[col] = df[col].astype("string").fillna("<NULL>")
    return df.reset_index(drop=True)


def compare_with_sql(query_name, pandas_df, columns):
    sql_path = SQL_RESULTS_DIR / SQL_RESULT_FILES[query_name]
    if not sql_path.exists():
        return {
            "query": query_name,
            "pandas_rows": len(pandas_df),
            "sql_rows": pd.NA,
            "comparison_status": "SQL_RESULT_MISSING",
            "details": f"Export MySQL result to {sql_path.relative_to(PROJECT_ROOT)}",
        }
    sql_df = pd.read_csv(sql_path)
    missing = sorted(set(columns) - set(sql_df.columns))
    if missing:
        return {
            "query": query_name, "pandas_rows": len(pandas_df),
            "sql_rows": len(sql_df), "comparison_status": "SQL_COLUMNS_MISSING",
            "details": f"SQL CSV is missing columns: {missing}",
        }
    left = normalize_for_comparison(pandas_df, columns)
    right = normalize_for_comparison(sql_df, columns)
    # Sort both results by all output columns so row order does not cause false mismatches.
    sort_cols = columns
    left = left.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    right = right.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    try:
        assert_frame_equal(left, right, check_dtype=False, check_like=False, atol=1e-5, rtol=1e-6)
        status, details = "MATCH", "Pandas and MySQL results match."
    except AssertionError as exc:
        status, details = "MISMATCH", str(exc).splitlines()[0:3]
        details = " ".join(details)
    return {
        "query": query_name, "pandas_rows": len(pandas_df),
        "sql_rows": len(sql_df), "comparison_status": status,
        "details": details,
    }


def main():
    PANDAS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    orders, items, products = load_data()

    reports = {
        "q2_third_order": q2_third_order(orders),
        "q4_top3_products_by_category": q4_top3_products_by_category(items, products),
        "q5_previous_order": q5_previous_order(orders),
        "q7_monthly_running_revenue": q7_monthly_running_revenue(orders, items),
        "q9_month_over_month_growth": q9_month_over_month_growth(orders, items),
    }
    comparison_rows = []
    for name, report in reports.items():
        output_path = PANDAS_OUTPUT_DIR / f"{name}.csv"
        report.to_csv(output_path, index=False)
        comparison_rows.append(compare_with_sql(name, report, list(report.columns)))
        print(f"Saved Pandas report: {output_path.relative_to(PROJECT_ROOT)}")

    comparison = pd.DataFrame(comparison_rows)
    comparison_path = PANDAS_OUTPUT_DIR / "sql_vs_pandas_comparison.csv"
    comparison.to_csv(comparison_path, index=False)
    print("\nSQL vs Pandas comparison:")
    print(comparison.to_string(index=False))
    print(f"\nSaved comparison summary: {comparison_path.relative_to(PROJECT_ROOT)}")
    if comparison["comparison_status"].eq("MISMATCH").any():
        sys.exit(2)


if __name__ == "__main__":
    main()
