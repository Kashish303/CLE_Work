from pathlib import Path
from pyspark.sql import functions as F
from src.spark_session import get_spark
from src.olist_io import (read_csv, ORDERS_SCHEMA, ITEMS_SCHEMA, PRODUCTS_SCHEMA,
                          CUSTOMERS_SCHEMA, SELLERS_SCHEMA)


def main():
    spark = get_spark("Olist_Fact_Dimension_ETL")
    base = "data/source"
    out = Path("data/output/warehouse")
    try:
        orders = read_csv(spark, base, "olist_orders_dataset.csv", ORDERS_SCHEMA)
        items = read_csv(spark, base, "olist_order_items_dataset.csv", ITEMS_SCHEMA)
        products = read_csv(spark, base, "olist_products_dataset.csv", PRODUCTS_SCHEMA)
        customers = read_csv(spark, base, "olist_customers_dataset.csv", CUSTOMERS_SCHEMA)
        sellers = read_csv(spark, base, "olist_sellers_dataset.csv", SELLERS_SCHEMA)

        orders = (orders.withColumn("order_purchase_timestamp", F.to_timestamp("order_purchase_timestamp"))
                  .withColumn("order_status", F.lower(F.trim("order_status")))
                  .dropDuplicates(["order_id"]).filter(F.col("order_id").isNotNull()))
        items = (items.dropDuplicates(["order_id", "order_item_id"])
                 .filter(F.col("order_id").isNotNull() & F.col("product_id").isNotNull() & F.col("price").isNotNull()))
        products = products.dropDuplicates(["product_id"])
        customers = customers.dropDuplicates(["customer_id"])
        sellers = sellers.dropDuplicates(["seller_id"])

        dim_customers = customers.select("customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state")
        dim_products = products.select("product_id", "product_category_name", "product_name_lenght", "product_description_lenght", "product_photos_qty", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm")
        dim_sellers = sellers.select("seller_id", "seller_zip_code_prefix", "seller_city", "seller_state")

        fact_order_items = (orders.select("order_id", "customer_id", "order_status", "order_purchase_timestamp")
            .join(items, "order_id", "inner")
            .join(products.select("product_id", "product_category_name"), "product_id", "left")
            .withColumn("item_revenue", F.col("price"))
            .withColumn("order_year", F.year("order_purchase_timestamp"))
            .withColumn("order_month", F.month("order_purchase_timestamp")))

        fact_monthly_sales = (fact_order_items.filter(F.col("order_status") == "delivered")
            .withColumn("sales_month", F.date_format("order_purchase_timestamp", "yyyy-MM"))
            .groupBy("sales_month", "order_year", "order_month", "product_category_name")
            .agg(F.countDistinct("order_id").alias("delivered_order_count"),
                 F.sum("item_revenue").alias("total_item_revenue"),
                 F.sum("freight_value").alias("total_freight_value")))

        outputs = {
            "dim_customers": (dim_customers, []),
            "dim_products": (dim_products, []),
            "dim_sellers": (dim_sellers, []),
            "fact_order_items": (fact_order_items, ["order_year", "order_month"]),
            "fact_monthly_sales": (fact_monthly_sales, ["order_year", "order_month"]),
        }
        for name, (df, partitions) in outputs.items():
            writer = df.write.mode("overwrite")
            if partitions:
                writer = writer.partitionBy(*partitions)
            writer.parquet(str(out / name))
            print(f"Wrote {name}: {out / name}")
        print("Olist fact/dimension ETL completed.")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
