SELECT   CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
              THEN 'atrasado' ELSE 'no_prazo' END   AS entrega,
         COUNT(*)                                   AS avaliacoes,
         ROUND(AVG(r.review_score), 2)              AS nota_media
FROM     orders o
JOIN     order_reviews r ON r.order_id = o.order_id
WHERE    o.order_status = 'delivered'
  AND    o.order_delivered_customer_date IS NOT NULL
GROUP BY 1
ORDER BY nota_media;