-- Business impact: what does a late delivery do to the customer's review?
-- Some orders have more than one review, so we average them per order first.
WITH order_review AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM order_reviews
    GROUP BY order_id
),
delivered AS (
    SELECT
        order_id,
        CASE WHEN date(order_delivered_customer_date) > date(order_estimated_delivery_date)
             THEN 'Late' ELSE 'On time' END AS delivery_status
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
)
SELECT
    d.delivery_status,
    COUNT(*)                                                                  AS orders,
    ROUND(AVG(r.review_score), 2)                                             AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_bad_reviews
FROM delivered d
JOIN order_review r ON r.order_id = d.order_id
GROUP BY d.delivery_status;
