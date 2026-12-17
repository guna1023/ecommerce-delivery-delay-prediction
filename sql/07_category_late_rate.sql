-- Late-delivery rate by product category (categories with at least 100 delivered orders).
WITH order_category AS (
    SELECT DISTINCT
        oi.order_id,
        COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
)
SELECT
    oc.category,
    COUNT(*)                                     AS delivered_orders,
    SUM(CASE WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date)
             THEN 1 ELSE 0 END)                  AS late_orders,
    ROUND(100.0 * SUM(CASE WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date)
                           THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_pct
FROM order_category oc
JOIN orders o ON o.order_id = oc.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY oc.category
HAVING COUNT(*) >= 100
ORDER BY late_pct DESC;
