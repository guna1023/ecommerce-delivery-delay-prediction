-- Top 15 product categories by revenue, with their share of total revenue.
-- COALESCE picks the English name, falls back to the Portuguese name, then 'unknown'.
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    COUNT(DISTINCT oi.order_id)                                  AS orders,
    ROUND(SUM(oi.price), 2)                                      AS revenue,
    ROUND(100.0 * SUM(oi.price) / SUM(SUM(oi.price)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(oi.freight_value), 2)                              AS avg_freight
FROM order_items oi
JOIN orders   o ON o.order_id   = oi.order_id
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
WHERE o.order_status = 'delivered'
GROUP BY category
ORDER BY revenue DESC
LIMIT 15;
