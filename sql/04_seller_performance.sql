-- Sellers with the highest late-delivery rate (at least 30 delivered orders each).
-- DISTINCT makes sure an order with 2 items from the same seller is counted once.
WITH seller_orders AS (
    SELECT DISTINCT
        oi.seller_id,
        o.order_id,
        CASE WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date)
             THEN 1 ELSE 0 END AS is_late
    FROM order_items oi
    JOIN orders o ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT
    so.seller_id,
    s.seller_state,
    COUNT(*)                                   AS delivered_orders,
    SUM(so.is_late)                            AS late_orders,
    ROUND(100.0 * SUM(so.is_late) / COUNT(*), 2) AS late_pct
FROM seller_orders so
JOIN sellers s ON s.seller_id = so.seller_id
GROUP BY so.seller_id, s.seller_state
HAVING COUNT(*) >= 30
ORDER BY late_pct DESC
LIMIT 20;
