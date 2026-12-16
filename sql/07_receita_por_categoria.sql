SELECT   COALESCE(t.product_category_name_english,
                  p.product_category_name,
                  'sem_categoria')           AS categoria,
         COUNT(*)                            AS itens_vendidos,
         SUM(i.price)                        AS receita
FROM     order_items i
JOIN     orders o    ON o.order_id = i.order_id
JOIN     products p  ON p.product_id = i.product_id
LEFT JOIN product_category_name_translation t
         ON t.product_category_name = p.product_category_name
WHERE    o.order_status = 'delivered'
GROUP BY 1                                   -- 1 = primeira coluna do SELECT
HAVING   SUM(i.price) > 100000
ORDER BY receita DESC
LIMIT    10;