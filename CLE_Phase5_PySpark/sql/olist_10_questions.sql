-- Original MySQL 8.0+ Olist questions supplied for CLE Phase 5.
-- This file preserves the 10 source SQL questions for reference.
-- Run against imported Olist tables: orders, order_items, products.

-- Q1: Sequence each customer's orders
SELECT customer_id, order_id, order_purchase_timestamp,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS order_sequence
FROM olist_orders_dataset
ORDER BY customer_id, order_sequence;

-- Q2: Third order per customer
WITH ranked_orders AS (
    SELECT customer_id, order_id, order_purchase_timestamp, order_status,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS order_number
    FROM olist_orders_dataset
)
SELECT customer_id, order_id, order_purchase_timestamp, order_status
FROM ranked_orders WHERE order_number = 3 ORDER BY customer_id;

-- Q3: Product revenue rank (ties share rank)
WITH product_revenue AS (
    SELECT product_id, SUM(price * 1.0) AS total_item_revenue
    FROM olist_order_items_dataset GROUP BY product_id
)
SELECT product_id, total_item_revenue,
       RANK() OVER (ORDER BY total_item_revenue DESC) AS revenue_rank
FROM product_revenue ORDER BY revenue_rank, product_id;

-- Q4: Top three products by revenue within category (dense rank)
WITH product_revenue AS (
    SELECT p.product_category_name, oi.product_id, SUM(oi.price) AS total_item_revenue
    FROM olist_order_items_dataset oi JOIN olist_products_dataset p ON oi.product_id = p.product_id
    GROUP BY p.product_category_name, oi.product_id
), ranked_products AS (
    SELECT product_category_name, product_id, total_item_revenue,
           DENSE_RANK() OVER (PARTITION BY product_category_name ORDER BY total_item_revenue DESC) AS category_rank
    FROM product_revenue
)
SELECT product_category_name, product_id, total_item_revenue, category_rank
FROM ranked_products WHERE category_rank <= 3
ORDER BY product_category_name, category_rank, product_id;

-- Q5: Previous order timestamp (LAG)
SELECT customer_id, order_id, order_purchase_timestamp,
       LAG(order_purchase_timestamp) OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS previous_order_timestamp
FROM olist_orders_dataset ORDER BY customer_id, order_purchase_timestamp;

-- Q6: Next order timestamp (LEAD)
SELECT customer_id, order_id, order_purchase_timestamp,
       LEAD(order_purchase_timestamp) OVER (PARTITION BY customer_id ORDER BY order_purchase_timestamp, order_id) AS next_order_timestamp
FROM olist_orders_dataset ORDER BY customer_id, order_purchase_timestamp;

-- Q7: Monthly delivered item revenue and running total
WITH monthly_revenue AS (
    SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month, SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
)
SELECT sales_month, monthly_revenue,
       SUM(monthly_revenue) OVER (ORDER BY sales_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue
FROM monthly_revenue ORDER BY sales_month;

-- Q8: Three-month moving average
WITH monthly_revenue AS (
    SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month, SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
)
SELECT sales_month, monthly_revenue,
       ROUND(AVG(monthly_revenue) OVER (ORDER BY sales_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS three_month_moving_average
FROM monthly_revenue ORDER BY sales_month;

-- Q9: Month-over-month delivered item revenue growth
WITH monthly_revenue AS (
    SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month, SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
), revenue_with_previous_month AS (
    SELECT sales_month, monthly_revenue,
           LAG(monthly_revenue) OVER (ORDER BY sales_month) AS previous_month_revenue
    FROM monthly_revenue
)
SELECT sales_month, monthly_revenue, previous_month_revenue,
       ROUND(100.0 * (monthly_revenue - previous_month_revenue) / NULLIF(previous_month_revenue, 0), 2) AS mom_growth_percentage
FROM revenue_with_previous_month ORDER BY sales_month;

-- Q10: Customer delivered item spend and dense rank
WITH customer_spend AS (
    SELECT o.customer_id, SUM(oi.price) AS total_item_spend
    FROM olist_orders_dataset o JOIN olist_order_items_dataset oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.customer_id
)
SELECT customer_id, total_item_spend,
       DENSE_RANK() OVER (ORDER BY total_item_spend DESC) AS spend_rank
FROM customer_spend ORDER BY spend_rank, customer_id;
