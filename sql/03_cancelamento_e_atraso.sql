
SELECT   DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
         COUNT(*)                                            AS pedidos,
         COUNT(*) FILTER (WHERE order_status = 'canceled')   AS cancelados,
         ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled')
               / COUNT(*), 2)                                AS taxa_cancelamento_pct
FROM     orders
GROUP BY 1
ORDER BY 1;

SELECT   DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
         COUNT(*)                                            AS entregues,
         COUNT(*) FILTER (WHERE order_delivered_customer_date::date
                                > order_estimated_delivery_date::date) AS atrasados,
         ROUND(100.0 * COUNT(*) FILTER (WHERE order_delivered_customer_date::date
                                > order_estimated_delivery_date::date)
               / COUNT(*), 2)                                AS pct_atraso
FROM     orders
WHERE    order_status = 'delivered'
  AND    order_delivered_customer_date IS NOT NULL
GROUP BY 1
ORDER BY 1;

SELECT   COUNT(*)                                            AS atrasados,
         ROUND(AVG(order_delivered_customer_date::date
                   - order_estimated_delivery_date::date), 1) AS dias_medios_de_atraso
FROM     orders
WHERE    order_status = 'delivered'
  AND    order_delivered_customer_date::date > order_estimated_delivery_date::date;