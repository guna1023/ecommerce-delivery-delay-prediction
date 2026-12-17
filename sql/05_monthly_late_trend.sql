-- Late-delivery rate by purchase month. Look for spikes and try to explain them
-- (holiday / Black Friday peaks, supply-chain problems...). Months with few orders are noisy.
SELECT
    strftime('%Y-%m', order_purchase_timestamp)  AS month,
    COUNT(*)                                     AS delivered_orders,
    SUM(is_late)                                 AS late_orders,
    ROUND(100.0 * SUM(is_late) / COUNT(*), 2)    AS late_pct,
    ROUND(AVG(delivery_days), 1)                 AS avg_delivery_days
FROM (
    SELECT
        order_purchase_timestamp,
        CASE WHEN date(order_delivered_customer_date) > date(order_estimated_delivery_date)
             THEN 1 ELSE 0 END AS is_late,
        julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp) AS delivery_days
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
)
GROUP BY month
ORDER BY month;
