SELECT   DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
         COUNT(*)                                            AS pedidos
FROM     orders
WHERE    order_status = 'delivered'
GROUP BY 1
ORDER BY 1;