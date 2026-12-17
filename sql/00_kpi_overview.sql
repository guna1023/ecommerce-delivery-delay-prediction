-- KPI cards: how many delivered orders, how many were late, average delivery time.
-- "Late" = delivered on a calendar day AFTER the promised (estimated) delivery date.
SELECT
    COUNT(*)                                                    AS delivered_orders,
    SUM(is_late)                                                AS late_orders,
    ROUND(100.0 * SUM(is_late) / COUNT(*), 2)                   AS late_pct,
    ROUND(AVG(actual_days), 1)                                  AS avg_delivery_days,
    ROUND(AVG(promised_days), 1)                                AS avg_promised_days
FROM (
    SELECT
        CASE WHEN date(order_delivered_customer_date) > date(order_estimated_delivery_date)
             THEN 1 ELSE 0 END                                                      AS is_late,
        julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp) AS actual_days,
        julianday(order_estimated_delivery_date) - julianday(order_purchase_timestamp) AS promised_days
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
);
