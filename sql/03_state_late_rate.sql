-- Which customer states get their orders late most often?
-- States with fewer than 30 delivered orders are dropped (too few to trust).
WITH delivered AS (
    SELECT
        c.customer_state,
        CASE WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date)
             THEN 1 ELSE 0 END AS is_late,
        julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp) AS delivery_days
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT
    customer_state,
    COUNT(*)                                   AS delivered_orders,
    SUM(is_late)                               AS late_orders,
    ROUND(100.0 * SUM(is_late) / COUNT(*), 2)  AS late_pct,
    ROUND(AVG(delivery_days), 1)               AS avg_delivery_days
FROM delivered
GROUP BY customer_state
HAVING COUNT(*) >= 30
ORDER BY late_pct DESC;
