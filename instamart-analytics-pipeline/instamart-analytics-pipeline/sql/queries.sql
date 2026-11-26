-- STAGE 4: analysis queries.
-- Each block starts with "-- name: <query_name>". src/04_run_sql_analysis.py runs
-- every block and saves the result to data/analysis/<query_name>.csv
-- Covers: JOINs, GROUP BY, subqueries, CTEs and window functions.

-- name: kpi_summary
SELECT COUNT(*)                                   AS total_orders,
       COUNT(DISTINCT o.user_id)                  AS total_customers,
       ROUND(SUM(o.total_amount), 0)              AS total_revenue,
       ROUND(AVG(o.total_amount), 2)              AS avg_order_value,
       ROUND(AVG(d.delivery_time_min), 2)         AS avg_delivery_min,
       ROUND(100.0 * AVG(d.is_delayed), 2)        AS delay_pct
FROM orders o
JOIN delivery_logs d ON d.order_id = o.order_id;

-- name: orders_by_hour
SELECT order_hour_of_day AS hour,
       COUNT(*)          AS orders,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS pct_of_orders
FROM orders
GROUP BY order_hour_of_day
ORDER BY orders DESC;

-- name: orders_by_weekday_hour
SELECT CASE order_dow WHEN 0 THEN 'Sat' WHEN 1 THEN 'Sun' WHEN 2 THEN 'Mon'
                      WHEN 3 THEN 'Tue' WHEN 4 THEN 'Wed' WHEN 5 THEN 'Thu'
                      ELSE 'Fri' END AS weekday,
       order_dow,
       order_hour_of_day AS hour,
       COUNT(*)          AS orders
FROM orders
GROUP BY order_dow, order_hour_of_day
ORDER BY order_dow, order_hour_of_day;

-- name: monthly_orders_by_city
SELECT order_month,
       city,
       COUNT(*)                       AS orders,
       ROUND(SUM(total_amount), 0)    AS revenue,
       ROUND(AVG(total_amount), 2)    AS avg_order_value
FROM orders
GROUP BY order_month, city
ORDER BY order_month, city;

-- name: city_summary
SELECT o.city,
       COUNT(*)                            AS orders,
       COUNT(DISTINCT o.user_id)           AS customers,
       ROUND(SUM(o.total_amount), 0)       AS revenue,
       ROUND(AVG(o.total_amount), 2)       AS avg_order_value,
       ROUND(AVG(d.delivery_time_min), 2)  AS avg_delivery_min,
       ROUND(100.0 * AVG(d.is_delayed), 2) AS delay_pct
FROM orders o
JOIN delivery_logs d ON d.order_id = o.order_id
GROUP BY o.city
ORDER BY orders DESC;

-- name: category_sales
SELECT p.department                                         AS category,
       SUM(oi.quantity)                                     AS units_sold,
       ROUND(SUM(oi.quantity * p.price), 0)                 AS revenue,
       ROUND(100.0 * SUM(oi.quantity * p.price)
             / SUM(SUM(oi.quantity * p.price)) OVER (), 2)  AS revenue_share_pct,
       ROUND(100.0 * AVG(oi.reordered), 2)                  AS reorder_rate_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
WHERE p.is_placeholder_dept = 0
GROUP BY p.department
ORDER BY revenue DESC;

-- name: top_products
SELECT p.product_name,
       p.department AS category,
       SUM(oi.quantity)                      AS units_sold,
       ROUND(SUM(oi.quantity * p.price), 0)  AS revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.department
ORDER BY units_sold DESC
LIMIT 20;

-- name: zone_delay
-- Every zone with its delay %, flagged against the overall average (subquery).
SELECT zone, city, orders, avg_delivery_min, delay_pct,
       ROUND(delay_pct - (SELECT 100.0 * AVG(is_delayed) FROM delivery_logs), 2) AS vs_overall_pts,
       CASE WHEN delay_pct > (SELECT 100.0 * AVG(is_delayed) FROM delivery_logs)
            THEN 'HIGH DELAY' ELSE 'OK' END AS status
FROM (
    SELECT zone, city,
           COUNT(*)                            AS orders,
           ROUND(AVG(delivery_time_min), 2)    AS avg_delivery_min,
           ROUND(100.0 * AVG(is_delayed), 2)   AS delay_pct
    FROM delivery_logs
    GROUP BY zone, city
) z
ORDER BY delay_pct DESC;

-- name: high_delay_zones
-- Only zones whose delay % is above the overall rate (subquery in WHERE).
SELECT zone, city,
       COUNT(*)                          AS orders,
       ROUND(AVG(delivery_time_min), 2)  AS avg_delivery_min,
       ROUND(100.0 * AVG(is_delayed), 2) AS delay_pct
FROM delivery_logs
GROUP BY zone, city
HAVING 100.0 * AVG(is_delayed) > (SELECT 100.0 * AVG(is_delayed) FROM delivery_logs)
ORDER BY delay_pct DESC;

-- name: delay_by_hour
SELECT o.order_hour_of_day                 AS hour,
       COUNT(*)                            AS orders,
       ROUND(AVG(d.delivery_time_min), 2)  AS avg_delivery_min,
       ROUND(100.0 * AVG(d.is_delayed), 2) AS delay_pct
FROM orders o
JOIN delivery_logs d ON d.order_id = o.order_id
GROUP BY o.order_hour_of_day
ORDER BY hour;

-- name: top_10_customers
WITH spend AS (
    SELECT user_id, COUNT(*) AS orders, ROUND(SUM(total_amount), 0) AS total_spent
    FROM orders
    GROUP BY user_id
)
SELECT s.user_id, c.city, c.zone, s.orders, s.total_spent,
       ROUND(s.total_spent * 1.0 / s.orders, 2) AS avg_order_value
FROM spend s
JOIN customers c ON c.user_id = s.user_id
ORDER BY s.total_spent DESC
LIMIT 10;

-- name: customer_order_frequency
-- Subquery: bucket customers by how many orders they placed.
SELECT CASE WHEN n_orders = 1            THEN '1 order'
            WHEN n_orders BETWEEN 2 AND 5   THEN '2-5 orders'
            WHEN n_orders BETWEEN 6 AND 15  THEN '6-15 orders'
            ELSE '16+ orders' END AS segment,
       COUNT(*)                   AS customers,
       ROUND(AVG(total_spent), 0) AS avg_lifetime_spend
FROM (SELECT user_id, COUNT(*) AS n_orders, SUM(total_amount) AS total_spent
      FROM orders GROUP BY user_id) t
GROUP BY segment
ORDER BY MIN(n_orders);
