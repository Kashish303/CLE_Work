from pyspark.sql import functions as F, Window


def dataframe_queries(orders, items, products):
    # Q1: sequence of each customer's orders
    w_customer = Window.partitionBy("customer_id").orderBy("order_purchase_timestamp", "order_id")
    q1 = orders.select("customer_id", "order_id", "order_purchase_timestamp").withColumn("order_sequence", F.row_number().over(w_customer)).orderBy("customer_id", "order_sequence")

    # Q2: third order per customer
    q2 = (orders.withColumn("order_number", F.row_number().over(w_customer))
          .filter(F.col("order_number") == 3)
          .select("customer_id", "order_id", "order_purchase_timestamp", "order_status")
          .orderBy("customer_id"))

    # Q3: product revenue rank; ties share rank and gaps are retained
    product_revenue = items.groupBy("product_id").agg(F.sum(F.col("price").cast("double")).alias("total_item_revenue"))
    w_revenue = Window.orderBy(F.col("total_item_revenue").desc())
    q3 = product_revenue.withColumn("revenue_rank", F.rank().over(w_revenue)).orderBy("revenue_rank", "product_id")

    # Q4: dense rank of products within category
    category_revenue = (items.join(products, "product_id", "inner")
        .groupBy("product_category_name", "product_id")
        .agg(F.sum("price").alias("total_item_revenue")))
    w_category = Window.partitionBy("product_category_name").orderBy(F.col("total_item_revenue").desc())
    q4 = (category_revenue.withColumn("category_rank", F.dense_rank().over(w_category))
          .filter(F.col("category_rank") <= 3)
          .select("product_category_name", "product_id", "total_item_revenue", "category_rank")
          .orderBy("product_category_name", "category_rank", "product_id"))

    # Q5 and Q6: previous and next order timestamp per customer
    q5 = (orders.select("customer_id", "order_id", "order_purchase_timestamp")
          .withColumn("previous_order_timestamp", F.lag("order_purchase_timestamp", 1).over(w_customer))
          .orderBy("customer_id", "order_purchase_timestamp", "order_id"))
    q6 = (orders.select("customer_id", "order_id", "order_purchase_timestamp")
          .withColumn("next_order_timestamp", F.lead("order_purchase_timestamp", 1).over(w_customer))
          .orderBy("customer_id", "order_purchase_timestamp", "order_id"))

    # Shared delivered monthly revenue for Q7-Q9
    delivered_monthly = (orders.filter(F.col("order_status") == "delivered")
        .join(items, "order_id", "inner")
        .withColumn("sales_month", F.date_format("order_purchase_timestamp", "yyyy-MM"))
        .groupBy("sales_month")
        .agg(F.sum("price").alias("monthly_revenue")))
    w_running = Window.orderBy("sales_month").rowsBetween(Window.unboundedPreceding, Window.currentRow)
    q7 = delivered_monthly.withColumn("running_revenue", F.sum("monthly_revenue").over(w_running)).orderBy("sales_month")
    w_3month = Window.orderBy("sales_month").rowsBetween(-2, Window.currentRow)
    q8 = delivered_monthly.withColumn("three_month_moving_average", F.round(F.avg("monthly_revenue").over(w_3month), 2)).orderBy("sales_month")
    w_month = Window.orderBy("sales_month")
    q9 = (delivered_monthly
        .withColumn("previous_month_revenue", F.lag("monthly_revenue", 1).over(w_month))
        .withColumn("mom_growth_percentage", F.round(F.lit(100.0) * (F.col("monthly_revenue") - F.col("previous_month_revenue")) / F.when(F.col("previous_month_revenue") != 0, F.col("previous_month_revenue")), 2))
        .orderBy("sales_month"))

    # Q10: delivered item spend by customer and dense rank
    customer_spend = (orders.filter(F.col("order_status") == "delivered")
        .join(items, "order_id", "inner")
        .groupBy("customer_id")
        .agg(F.sum("price").alias("total_item_spend")))
    q10 = customer_spend.withColumn("spend_rank", F.dense_rank().over(Window.orderBy(F.col("total_item_spend").desc()))).orderBy("spend_rank", "customer_id")
    return {f"q{i}": q for i, q in enumerate([q1,q2,q3,q4,q5,q6,q7,q8,q9,q10], start=1)}


def register_views(orders, items, products):
    orders.createOrReplaceTempView("olist_orders_dataset")
    items.createOrReplaceTempView("olist_order_items_dataset")
    products.createOrReplaceTempView("olist_products_dataset")


def spark_sql_queries(spark):
    statements = {
        "q1": """SELECT customer_id, order_id, order_purchase_timestamp, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS order_sequence FROM olist_orders_dataset ORDER BY customer_id, order_sequence""",
        "q2": """WITH ranked_orders AS (SELECT customer_id, order_id, order_purchase_timestamp, order_status, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS order_number FROM olist_orders_dataset) SELECT customer_id, order_id, order_purchase_timestamp, order_status FROM ranked_orders WHERE order_number = 3 ORDER BY customer_id""",
        "q3": """WITH product_revenue AS (SELECT product_id, SUM(CAST(price AS DOUBLE)) AS total_item_revenue FROM olist_order_items_dataset GROUP BY product_id) SELECT product_id, total_item_revenue, RANK() OVER (ORDER BY total_item_revenue DESC) AS revenue_rank FROM product_revenue ORDER BY revenue_rank, product_id""",
        "q4": """WITH product_revenue AS (SELECT p.product_category_name, oi.product_id, SUM(oi.price) AS total_item_revenue FROM olist_order_items_dataset oi JOIN olist_products_dataset p ON oi.product_id = p.product_id GROUP BY p.product_category_name, oi.product_id), ranked_products AS (SELECT product_category_name, product_id, total_item_revenue, DENSE_RANK() OVER (PARTITION BY product_category_name ORDER BY total_item_revenue DESC) AS category_rank FROM product_revenue) SELECT product_category_name, product_id, total_item_revenue, category_rank FROM ranked_products WHERE category_rank <= 3 ORDER BY product_category_name, category_rank, product_id""",
        "q5": """SELECT customer_id, order_id, order_purchase_timestamp, LAG(order_purchase_timestamp) OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS previous_order_timestamp FROM olist_orders_dataset ORDER BY customer_id, order_purchase_timestamp, order_id""",
        "q6": """SELECT customer_id, order_id, order_purchase_timestamp, LEAD(order_purchase_timestamp) OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS next_order_timestamp FROM olist_orders_dataset ORDER BY customer_id, order_purchase_timestamp, order_id""",
        "q7": """WITH monthly_revenue AS (SELECT DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM') AS sales_month, SUM(oi.price) AS monthly_revenue FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id WHERE o.order_status = 'delivered' GROUP BY DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM')) SELECT sales_month, monthly_revenue, SUM(monthly_revenue) OVER (ORDER BY sales_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue FROM monthly_revenue ORDER BY sales_month""",
        "q8": """WITH monthly_revenue AS (SELECT DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM') AS sales_month, SUM(oi.price) AS monthly_revenue FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id WHERE o.order_status = 'delivered' GROUP BY DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM')) SELECT sales_month, monthly_revenue, ROUND(AVG(monthly_revenue) OVER (ORDER BY sales_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS three_month_moving_average FROM monthly_revenue ORDER BY sales_month""",
        "q9": """WITH monthly_revenue AS (SELECT DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM') AS sales_month, SUM(oi.price) AS monthly_revenue FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id WHERE o.order_status = 'delivered' GROUP BY DATE_FORMAT(o.order_purchase_timestamp, 'yyyy-MM')), revenue_with_previous_month AS (SELECT sales_month, monthly_revenue, LAG(monthly_revenue) OVER (ORDER BY sales_month) AS previous_month_revenue FROM monthly_revenue) SELECT sales_month, monthly_revenue, previous_month_revenue, ROUND(100.0 * (monthly_revenue - previous_month_revenue) / NULLIF(previous_month_revenue, 0), 2) AS mom_growth_percentage FROM revenue_with_previous_month ORDER BY sales_month""",
        "q10": """WITH customer_spend AS (SELECT o.customer_id, SUM(oi.price) AS total_item_spend FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id WHERE o.order_status = 'delivered' GROUP BY o.customer_id) SELECT customer_id, total_item_spend, DENSE_RANK() OVER (ORDER BY total_item_spend DESC) AS spend_rank FROM customer_spend ORDER BY spend_rank, customer_id""",
    }
    return {name: spark.sql(sql) for name, sql in statements.items()}
