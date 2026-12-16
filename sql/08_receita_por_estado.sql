SELECT   c.customer_state,
         COUNT(DISTINCT o.order_id)                          AS pedidos,
         SUM(i.price)                                        AS receita,
         ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2) AS ticket_medio
FROM     orders o
JOIN     customers c   ON c.customer_id = o.customer_id
JOIN     order_items i ON i.order_id = o.order_id
WHERE    o.order_status = 'delivered'          -- só vendas concluídas
GROUP BY c.customer_state
HAVING   COUNT(DISTINCT o.order_id) > 100      -- ignora estados com pouco volume
ORDER BY receita DESC
LIMIT    10;