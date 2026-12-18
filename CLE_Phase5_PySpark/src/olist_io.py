from pathlib import Path
from pyspark.sql import functions as F, types as T

ORDERS_SCHEMA = T.StructType([
    T.StructField("order_id", T.StringType(), True),
    T.StructField("customer_id", T.StringType(), True),
    T.StructField("order_status", T.StringType(), True),
    T.StructField("order_purchase_timestamp", T.StringType(), True),
    T.StructField("order_approved_at", T.StringType(), True),
    T.StructField("order_delivered_carrier_date", T.StringType(), True),
    T.StructField("order_delivered_customer_date", T.StringType(), True),
    T.StructField("order_estimated_delivery_date", T.StringType(), True),
])
ITEMS_SCHEMA = T.StructType([
    T.StructField("order_id", T.StringType(), True),
    T.StructField("order_item_id", T.IntegerType(), True),
    T.StructField("product_id", T.StringType(), True),
    T.StructField("seller_id", T.StringType(), True),
    T.StructField("shipping_limit_date", T.StringType(), True),
    T.StructField("price", T.DoubleType(), True),
    T.StructField("freight_value", T.DoubleType(), True),
])
PRODUCTS_SCHEMA = T.StructType([
    T.StructField("product_id", T.StringType(), True),
    T.StructField("product_category_name", T.StringType(), True),
    T.StructField("product_name_lenght", T.IntegerType(), True),
    T.StructField("product_description_lenght", T.IntegerType(), True),
    T.StructField("product_photos_qty", T.IntegerType(), True),
    T.StructField("product_weight_g", T.DoubleType(), True),
    T.StructField("product_length_cm", T.DoubleType(), True),
    T.StructField("product_height_cm", T.DoubleType(), True),
    T.StructField("product_width_cm", T.DoubleType(), True),
])
CUSTOMERS_SCHEMA = T.StructType([
    T.StructField("customer_id", T.StringType(), True),
    T.StructField("customer_unique_id", T.StringType(), True),
    T.StructField("customer_zip_code_prefix", T.IntegerType(), True),
    T.StructField("customer_city", T.StringType(), True),
    T.StructField("customer_state", T.StringType(), True),
])
SELLERS_SCHEMA = T.StructType([
    T.StructField("seller_id", T.StringType(), True),
    T.StructField("seller_zip_code_prefix", T.IntegerType(), True),
    T.StructField("seller_city", T.StringType(), True),
    T.StructField("seller_state", T.StringType(), True),
])


def read_csv(spark, base: str, filename: str, schema=None):
    path = Path(base) / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required CSV not found: {path}")
    reader = spark.read.option("header", True).option("mode", "PERMISSIVE")
    if schema is not None:
        reader = reader.schema(schema)
    else:
        reader = reader.option("inferSchema", True)
    return reader.csv(str(path))


def load_core(spark, base="data/source"):
    orders = read_csv(spark, base, "olist_orders_dataset.csv", ORDERS_SCHEMA)
    items = read_csv(spark, base, "olist_order_items_dataset.csv", ITEMS_SCHEMA)
    products = read_csv(spark, base, "olist_products_dataset.csv", PRODUCTS_SCHEMA)
    orders = (orders
        .withColumn("order_purchase_timestamp", F.to_timestamp("order_purchase_timestamp"))
        .withColumn("order_status", F.lower(F.trim("order_status")))
        .dropDuplicates(["order_id"]))
    items = items.dropDuplicates(["order_id", "order_item_id"])
    products = products.dropDuplicates(["product_id"])
    return orders, items, products
