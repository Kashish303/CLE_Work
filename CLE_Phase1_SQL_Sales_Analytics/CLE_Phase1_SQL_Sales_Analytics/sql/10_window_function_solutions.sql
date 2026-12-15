-- Olist E-commerce: 10 Window Function Questions and Solutions
-- SQL dialect: MySQL 8.0+
-- Required tables: olist_orders_dataset, olist_order_items_dataset, olist_products_dataset
-- Run after importing the original Olist CSV files into tables with these names.


-- QUESTION 1: Assign a sequence number to each order placed by a customer, from earliest to latest.

SELECT
    customer_id,
    order_id,
    order_purchase_timestamp,
    ROW_NUMBER() OVER (
        PARTITION BY customer_id
        ORDER BY order_purchase_timestamp, order_id
    ) AS order_sequence
FROM olist_orders_dataset
ORDER BY customer_id, order_sequence;



-- QUESTION 2: Find each customer's third order. Return the customer ID, order ID, purchase timestamp, and order status.

WITH ranked_orders AS (
    SELECT
        customer_id,
        order_id,
        order_purchase_timestamp,
        order_status,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY order_purchase_timestamp, order_id
        ) AS order_number
    FROM olist_orders_dataset
)
SELECT
    customer_id,
    order_id,
    order_purchase_timestamp,
    order_status
FROM ranked_orders
WHERE order_number = 3
ORDER BY customer_id;



-- QUESTION 3: Calculate each product's total item revenue and rank products from highest to lowest revenue. Include ties in the ranking.

WITH product_revenue AS (
    SELECT
        oi.product_id,
        SUM(oi.price * 1.0) AS total_item_revenue
    FROM olist_order_items_dataset AS oi
    GROUP BY oi.product_id
)
SELECT
    product_id,
    total_item_revenue,
    RANK() OVER (ORDER BY total_item_revenue DESC) AS revenue_rank
FROM product_revenue
ORDER BY revenue_rank, product_id;



-- QUESTION 4: Find the top three products by item revenue within each product category. Use DENSE_RANK so products with equal revenue share a rank.

WITH product_revenue AS (
    SELECT
        p.product_category_name,
        oi.product_id,
        SUM(oi.price) AS total_item_revenue
    FROM olist_order_items_dataset AS oi
    JOIN olist_products_dataset AS p
        ON oi.product_id = p.product_id
    GROUP BY p.product_category_name, oi.product_id
),
ranked_products AS (
    SELECT
        product_category_name,
        product_id,
        total_item_revenue,
        DENSE_RANK() OVER (
            PARTITION BY product_category_name
            ORDER BY total_item_revenue DESC
        ) AS category_rank
    FROM product_revenue
)
SELECT
    product_category_name,
    product_id,
    total_item_revenue,
    category_rank
FROM ranked_products
WHERE category_rank <= 3
ORDER BY product_category_name, category_rank, product_id;



-- QUESTION 5: For every customer order, show the date of that customer's previous order using LAG.

SELECT
    customer_id,
    order_id,
    order_purchase_timestamp,
    LAG(order_purchase_timestamp) OVER (
        PARTITION BY customer_id
        ORDER BY order_purchase_timestamp, order_id
    ) AS previous_order_timestamp
FROM olist_orders_dataset
ORDER BY customer_id, order_purchase_timestamp;



-- QUESTION 6: For every customer order, show the timestamp of that customer's next order using LEAD.

SELECT
    customer_id,
    order_id,
    order_purchase_timestamp,
    LEAD(order_purchase_timestamp) OVER (
        PARTITION BY customer_id
        ORDER BY order_purchase_timestamp, order_id
    ) AS next_order_timestamp
FROM olist_orders_dataset
ORDER BY customer_id, order_purchase_timestamp;



-- QUESTION 7: Calculate monthly item revenue and its cumulative running total across months. Use order purchase month and item price.

WITH monthly_revenue AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month,
        SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset AS o
    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
)
SELECT
    sales_month,
    monthly_revenue,
    SUM(monthly_revenue) OVER (
        ORDER BY sales_month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_revenue
FROM monthly_revenue
ORDER BY sales_month;



-- QUESTION 8: Calculate monthly item revenue and a three-month moving average. The window should include the current month and the two preceding rows.

WITH monthly_revenue AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month,
        SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset AS o
    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
)
SELECT
    sales_month,
    monthly_revenue,
    ROUND(
        AVG(monthly_revenue) OVER (
            ORDER BY sales_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS three_month_moving_average
FROM monthly_revenue
ORDER BY sales_month;



-- QUESTION 9: Calculate monthly delivered-order item revenue, previous month's revenue, and month-over-month percentage growth.

WITH monthly_revenue AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month,
        SUM(oi.price) AS monthly_revenue
    FROM olist_orders_dataset AS o
    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
),
revenue_with_previous_month AS (
    SELECT
        sales_month,
        monthly_revenue,
        LAG(monthly_revenue) OVER (ORDER BY sales_month) AS previous_month_revenue
    FROM monthly_revenue
)
SELECT
    sales_month,
    monthly_revenue,
    previous_month_revenue,
    ROUND(
        100.0 * (monthly_revenue - previous_month_revenue)
        / NULLIF(previous_month_revenue, 0),
        2
    ) AS mom_growth_percentage
FROM revenue_with_previous_month
ORDER BY sales_month;



-- QUESTION 10: Calculate each customer's total item spend across delivered orders and rank customers from highest to lowest spend. Customers with equal spend should receive the same dense rank.

WITH customer_spend AS (
    SELECT
        o.customer_id,
        SUM(oi.price) AS total_item_spend
    FROM olist_orders_dataset AS o
    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.customer_id
)
SELECT
    customer_id,
    total_item_spend,
    DENSE_RANK() OVER (ORDER BY total_item_spend DESC) AS spend_rank
FROM customer_spend
ORDER BY spend_rank, customer_id;

