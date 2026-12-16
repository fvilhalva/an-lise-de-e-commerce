# SQL no PostgreSQL: guia completo para analista de dados

Exemplos no dataset Olist. Versão em texto do PDF `guia-sql-postgresql.pdf`.

# Como usar este guia

Este guia cobre o SQL que um analista de dados usa no PostgreSQL: do `SELECT` básico até window functions, coorte, índices e leitura de planos de execução.

**Todos os exemplos rodam no banco do seu projeto**, com as tabelas do dataset Olist. Os exemplos marcados como consulta completa foram executados num banco com esse esquema antes de entrar no guia. Os trechos que são só um pedaço de consulta (um `WHERE` solto, por exemplo) aparecem sem o resultado e servem de ilustração.

## Como estudar

1. **Leia com o `psql` ou o VS Code aberto.** Rode cada exemplo, mude um detalhe e preveja o resultado antes de executar de novo.
2. **Os capítulos 2 a 7 são o núcleo.** É o que aparece em todo teste técnico de analista: filtros, funções, agregação, JOINs, subconsultas, CTEs e window functions.
3. **O capítulo 8 junta tudo** em padrões que você vai usar no projeto: crescimento mês a mês, coorte, recompra, RFM, curva ABC.
4. **Os capítulos 9 a 13** (criar tabelas, alterar dados, views, índices, transações) são importantes, mas aparecem menos no dia a dia de analista.
5. **No fim há exercícios com gabarito**, perguntas de entrevista e uma cola rápida.

## Onde cada capítulo entra no projeto

| Arquivo do projeto | Capítulos |
|---|---|
| `sql/00_schema.sql` | 9 (DDL e constraints) |
| `sql/00_views_tratadas.sql` | 3, 5, 6, 11 (funções, JOINs, CTEs, views) |
| `sql/01_vendas_por_mes.sql` | 3, 4, 7, 8 (datas, agregação, LAG) |
| `sql/02_ticket_medio.sql` | 4, 5 |
| `sql/03_cancelamento_e_atraso.sql` | 3, 4 (CASE, FILTER, datas) |
| `sql/04_atraso_x_nota.sql` | 5, 8 |
| `sql/05_retencao_coorte.sql` | 6, 7, 8 |
| `sql/06_otimizacao_explain.sql` | 12 |

## Convenções

- Palavras-chave do SQL em MAIÚSCULAS (`SELECT`, `FROM`), nomes de tabelas e colunas em minúsculas.
- `o` = `orders`, `i` = `order_items`, `c` = `customers`, `p` = `products`, `r` = `order_reviews`, `s` = `sellers`, `pg` = `order_payments`.
- Blocos de comandos do `psql` (os que começam com `\`) aparecem separados dos blocos de SQL.

> **Regra de ouro:** SQL é declarativo. Você descreve **o que** quer, e o banco decide **como** buscar. Seu trabalho é descrever certo, e o capítulo 12 mostra como verificar se o banco está buscando bem.

# Fundamentos

## O que é um banco relacional

Um banco relacional guarda dados em **tabelas** (relações). Cada tabela tem **colunas** com um tipo definido e **linhas** com os registros. As tabelas se ligam por **chaves**:

- **Chave primária (PK):** identifica cada linha de forma única. Ex.: `orders.order_id`.
- **Chave estrangeira (FK):** aponta pra a PK de outra tabela. Ex.: `orders.customer_id` aponta pra `customers.customer_id`.
- **Chave composta:** PK formada por mais de uma coluna. Ex.: `order_items (order_id, order_item_id)`.

O **PostgreSQL** é um banco relacional de código aberto, muito usado em empresas e em ferramentas de BI. O SQL dele segue o padrão ANSI com várias extensões úteis (`DISTINCT ON`, `FILTER`, `ILIKE`, `::`, `generate_series`, JSONB).

## Granularidade: a pergunta mais importante

Antes de escrever qualquer consulta, pergunte: **o que é uma linha desta tabela?**

| Tabela | 1 linha = | Chave |
|---|---|---|
| `orders` | 1 pedido | `order_id` |
| `order_items` | 1 item de um pedido | `(order_id, order_item_id)` |
| `order_payments` | 1 pagamento de um pedido | `(order_id, payment_sequential)` |
| `order_reviews` | 1 avaliação de um pedido | `(review_id, order_id)` |
| `customers` | 1 cliente **por pedido** | `customer_id` |
| `products` | 1 produto | `product_id` |
| `sellers` | 1 vendedor | `seller_id` |
| `product_category_name_translation` | 1 categoria | `product_category_name` |
| `geolocation` | 1 coordenada de um CEP (repete) | sem chave |

Quase todo erro de número em análise vem de ignorar a granularidade: somar a receita depois de juntar duas tabelas "muitos", contar `customer_id` achando que é pessoa, e assim por diante.

## O esquema do Olist

```text
customers 1 ──── N orders 1 ──── N order_items N ──── 1 products N ···· 1 category_translation
                       │                  │
                       │                  N
                       │                  │
                       │                  1 sellers
                       ├── 1 ──── N order_payments
                       └── 1 ──── N order_reviews

customers / sellers  ····  geolocation   (ligação lógica por CEP, sem FK)
```

## Tipos de dados do PostgreSQL

| Categoria | Tipos | Quando usar |
|---|---|---|
| Inteiros | `smallint`, `integer`, `bigint` | contagens, IDs numéricos, quantidades |
| Decimais exatos | `numeric(p, s)` | **dinheiro** e tudo que precisa de precisão |
| Decimais aproximados | `real`, `double precision` | medidas científicas, coordenadas |
| Texto | `text`, `varchar(n)`, `char(n)` | nomes, códigos. No Postgres, `text` e `varchar` têm o mesmo desempenho |
| Lógico | `boolean` | `true`, `false`, `null` |
| Data e hora | `date`, `time`, `timestamp`, `timestamptz`, `interval` | datas, momentos, durações |
| Identificador | `uuid` | IDs gerados sem sequência |
| Semiestruturado | `jsonb`, `json` | dados flexíveis, APIs |
| Coleções | `integer[]`, `text[]` | listas dentro de uma célula |
| Autoincremento | `GENERATED ALWAYS AS IDENTITY` (moderno), `serial` (antigo) | chave substituta |

> **Dinheiro é `numeric`, nunca `real` ou `double`.** Tipos aproximados acumulam erro de arredondamento: `0.1 + 0.2` em `double precision` não dá exatamente `0.3`.

**`timestamp` x `timestamptz`:** `timestamp` (sem fuso) guarda a data e hora "como estão". `timestamptz` guarda um instante absoluto e converte pro fuso da sessão ao mostrar. Pra dados de sistemas com usuários em vários fusos, prefira `timestamptz`. No Olist as datas não têm fuso, então o esquema usa `timestamp`.

## Conectando com o `psql`

```bash
psql -U felipe -d treino -h localhost
```

```bash
psql -U felipe -d treino -h localhost -f sql/arquivo.sql
```

```bash
psql -U felipe -d treino -h localhost -c "SELECT COUNT(*) FROM orders;"
```

Comandos do `psql` mais usados (começam com `\` e não levam `;`):

```text
\l              lista os bancos
\c banco        conecta em outro banco
\dt             lista as tabelas
\d tabela       mostra colunas, índices e chaves de uma tabela
\dv  \di  \df   lista views, índices, funções
\x              liga/desliga a exibição vertical (bom pra linhas largas)
\timing         mostra o tempo de cada consulta
\i arquivo.sql  executa um arquivo
\e              abre o último comando no editor
\r              limpa o comando pendente (prompt com "-#")
\pset pager off desliga o paginador
\q              sai
```

> **O prompt diz o estado.** `treino=#` está pronto pra um comando novo. `treino-#` está no meio de um comando que ainda não terminou com `;`. Se você se perder, use `\r`.

## A ordem lógica de execução

Você escreve nesta ordem:

```sql
SELECT   ...
FROM     ...
WHERE    ...
GROUP BY ...
HAVING   ...
ORDER BY ...
LIMIT    ...
```

O banco processa (logicamente) nesta outra:

```text
1. FROM / JOIN    monta o conjunto de linhas
2. WHERE          filtra linhas
3. GROUP BY       forma os grupos
4. HAVING         filtra grupos
5. SELECT         calcula as colunas (e as window functions)
6. DISTINCT       remove duplicatas
7. ORDER BY       ordena
8. LIMIT/OFFSET   corta
```

Isso explica várias regras que parecem arbitrárias:

- O `WHERE` não pode usar `SUM(...)`: os grupos ainda não existem no passo 2. Use `HAVING`.
- O `WHERE` não pode usar um alias criado no `SELECT`: o `SELECT` vem depois. O `ORDER BY` pode.
- Window functions não podem ir no `WHERE`: são calculadas no passo 5. Use uma CTE ou subconsulta.

## Sintaxe básica

- Comandos terminam com `;`.
- Comentário de linha: `-- texto`. Comentário de bloco: `/* texto */`.
- **Aspas simples** para textos: `'delivered'`.
- **Aspas duplas** para nomes de tabelas e colunas com maiúsculas ou espaços: `"Minha Coluna"`. Evite criar nomes assim.
- Nomes sem aspas são convertidos pra minúsculas: `SELECT Order_ID FROM Orders` funciona e vira `order_id`/`orders`.
- Quebras de linha e espaços não importam. Use-os pra legibilidade.

# Consultando dados

## SELECT e FROM

```sql
SELECT order_id, order_status, order_purchase_timestamp
FROM orders
LIMIT 5;
```

`SELECT *` traz todas as colunas. Use pra explorar, mas evite em consultas definitivas, views e painéis: fica mais lento, traz colunas que você não usa e quebra se a tabela mudar.

```sql
SELECT *
FROM products
LIMIT 3;
```

## Alias de colunas e de tabelas

```sql
SELECT o.order_id              AS pedido,
       o.order_status          AS status,
       o.order_purchase_timestamp AS comprado_em
FROM orders AS o
LIMIT 5;
```

- `AS` é opcional (`orders o` funciona igual), mas deixa mais claro.
- Alias com espaço ou maiúscula precisa de aspas duplas: `AS "Valor Total"`.

## Expressões no SELECT

O `SELECT` pode calcular colunas novas:

```sql
SELECT order_id,
       price,
       freight_value,
       price + freight_value              AS total_item,
       ROUND(freight_value / price * 100, 1) AS frete_pct_do_preco
FROM order_items
LIMIT 5;
```

## WHERE: filtrando linhas

```sql
SELECT order_id, order_status
FROM orders
WHERE order_status = 'canceled'
LIMIT 5;
```

### Operadores de comparação

| Operador | Significado |
|---|---|
| `=` | igual |
| `<>` ou `!=` | diferente |
| `<`, `<=`, `>`, `>=` | comparação |
| `BETWEEN a AND b` | entre a e b, **incluindo as pontas** |
| `IN (...)` | está na lista |
| `LIKE`, `ILIKE` | padrão de texto (ILIKE ignora maiúsculas) |
| `IS NULL`, `IS NOT NULL` | é (ou não é) nulo |

### AND, OR, NOT e parênteses

```sql
SELECT order_id, price, freight_value
FROM order_items
WHERE price > 1000
  AND freight_value < 20
LIMIT 5;
```

> **Cuidado com a precedência:** `AND` é avaliado antes de `OR`. Sempre use parênteses quando misturar os dois.

```sql
-- ERRADO: lê como "canceled" OU ("unavailable" E comprado em 2018)
WHERE order_status = 'canceled' OR order_status = 'unavailable'
  AND order_purchase_timestamp >= '2018-01-01'

-- CERTO
WHERE (order_status = 'canceled' OR order_status = 'unavailable')
  AND order_purchase_timestamp >= '2018-01-01'
```

### IN e NOT IN

```sql
SELECT order_status, COUNT(*) AS pedidos
FROM orders
WHERE order_status IN ('canceled', 'unavailable')
GROUP BY order_status;
```

### BETWEEN

```sql
SELECT COUNT(*) AS itens_entre_50_e_100
FROM order_items
WHERE price BETWEEN 50 AND 100;
```

> **BETWEEN com timestamp é uma armadilha.** `BETWEEN '2018-01-01' AND '2018-01-31'` para em `2018-01-31 00:00:00` e perde quase o dia 31 inteiro. Pra períodos, use `>=` no início e `<` no dia seguinte ao fim:

```sql
SELECT COUNT(*) AS pedidos_jan_2018
FROM orders
WHERE order_purchase_timestamp >= '2018-01-01'
  AND order_purchase_timestamp <  '2018-02-01';
```

### LIKE e ILIKE

- `%` = qualquer sequência de caracteres (inclusive vazia).
- `_` = exatamente um caractere.

```sql
SELECT DISTINCT product_category_name
FROM products
WHERE product_category_name LIKE 'casa%'
ORDER BY 1;
```

```sql
SELECT DISTINCT customer_city
FROM customers
WHERE customer_city ILIKE '%rio%'
ORDER BY 1
LIMIT 10;
```

`LIKE '%texto%'` (com `%` no início) não usa índice B-tree comum e obriga a ler a tabela toda. Em tabelas grandes, isso pesa.

## NULL: o valor desconhecido

`NULL` significa "desconhecido" ou "não se aplica". Não é zero, nem texto vazio. As regras:

1. **Qualquer comparação com NULL dá NULL** (nem verdadeiro, nem falso). Por isso `WHERE coluna = NULL` **nunca** retorna nada. Use `IS NULL`.
2. **O `WHERE` só mantém linhas onde a condição é verdadeira.** NULL é descartado.
3. **Contas com NULL dão NULL:** `5 + NULL` é `NULL`, `'a' || NULL` é `NULL`.
4. **Funções de agregação ignoram NULL** (exceto `COUNT(*)`).

```sql
SELECT COUNT(*)                              AS pedidos,
       COUNT(order_delivered_customer_date)  AS com_data_entrega,
       COUNT(*) - COUNT(order_delivered_customer_date) AS sem_data_entrega
FROM orders;
```

```sql
SELECT order_status, COUNT(*) AS sem_entrega
FROM orders
WHERE order_delivered_customer_date IS NULL
GROUP BY order_status
ORDER BY sem_entrega DESC;
```

### IS DISTINCT FROM

Compara tratando NULL como um valor comum: `NULL IS DISTINCT FROM NULL` é `false`, e `1 IS DISTINCT FROM NULL` é `true`. Útil pra comparar colunas que podem ser nulas.

```sql
SELECT COUNT(*) AS aprovacao_diferente_da_compra
FROM orders
WHERE order_approved_at IS DISTINCT FROM order_purchase_timestamp;
```

## ORDER BY

```sql
SELECT order_id, price
FROM order_items
ORDER BY price DESC
LIMIT 5;
```

- `ASC` (padrão) é crescente, `DESC` é decrescente.
- Pode ordenar por várias colunas: `ORDER BY customer_state, customer_city`.
- Pode usar alias do SELECT ou a posição da coluna: `ORDER BY 2 DESC`.
- **Onde ficam os NULL:** no Postgres, NULL é tratado como "maior que tudo". Fica no fim em `ASC` e no início em `DESC`. Controle com `NULLS FIRST` / `NULLS LAST`:

```sql
SELECT order_id, order_delivered_customer_date
FROM orders
ORDER BY order_delivered_customer_date DESC NULLS LAST
LIMIT 5;
```

## LIMIT, OFFSET e FETCH

```sql
SELECT order_id, price
FROM order_items
ORDER BY price DESC
LIMIT 5 OFFSET 5;     -- do 6º ao 10º mais caro
```

```sql
SELECT order_id, price
FROM order_items
ORDER BY price DESC
FETCH FIRST 5 ROWS ONLY;   -- forma do padrão SQL, igual a LIMIT 5
```

> **`LIMIT` sem `ORDER BY` devolve linhas em ordem indefinida.** Pode mudar entre execuções. Se a ordem importa (top N), sempre ordene.

## DISTINCT

Remove linhas repetidas do resultado:

```sql
SELECT DISTINCT customer_state
FROM customers
ORDER BY customer_state;
```

```sql
SELECT DISTINCT payment_type, payment_installments
FROM order_payments
ORDER BY payment_type, payment_installments
LIMIT 10;
```

> **DISTINCT não é remédio pra JOIN errado.** Se a consulta trouxe linhas duplicadas por causa de um JOIN, colocar DISTINCT esconde o problema e pode deixar as somas erradas. Entenda a causa (capítulo 5).

## DISTINCT ON (exclusivo do Postgres)

Mantém **a primeira linha de cada grupo**, segundo o `ORDER BY`. É o jeito mais curto de pegar "o mais recente de cada um".

```sql
-- a avaliação mais recente de cada pedido
SELECT DISTINCT ON (order_id)
       order_id, review_id, review_score, review_answer_timestamp
FROM order_reviews
ORDER BY order_id, review_answer_timestamp DESC
LIMIT 5;
```

Regra: as colunas do `DISTINCT ON (...)` precisam ser as primeiras do `ORDER BY`. O resto do `ORDER BY` decide qual linha de cada grupo fica.

# Funções e expressões

## Aritmética e a divisão inteira

Operadores: `+`, `-`, `*`, `/`, `%` (resto), `^` (potência).

> **Inteiro dividido por inteiro dá inteiro.** `7 / 2` é `3`, e `COUNT(...) / COUNT(*)` costuma dar `0`. Multiplique por `100.0` (ou converta pra `numeric`) antes de dividir.

```sql
SELECT 7 / 2         AS inteira,
       7 / 2.0       AS decimal,
       7::numeric / 2 AS convertida,
       7 % 2         AS resto;
```

```sql
-- taxa de cancelamento: ERRADO dá 0; CERTO dá o percentual
SELECT COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*)          AS errado,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS certo_pct
FROM orders;
```

## Conversão de tipos: CAST e `::`

```sql
SELECT CAST('2018-01-15' AS date)      AS com_cast,
       '2018-01-15'::date               AS com_dois_pontos,
       '42'::integer + 1                AS texto_para_numero,
       order_purchase_timestamp::date   AS so_a_data
FROM orders
LIMIT 3;
```

`::` é a forma do Postgres. `CAST(... AS ...)` é a do padrão SQL e funciona em todo banco.

## CASE: o "se" do SQL

```sql
SELECT order_id,
       price,
       CASE
           WHEN price < 50   THEN 'barato'
           WHEN price < 200  THEN 'médio'
           WHEN price < 1000 THEN 'caro'
           ELSE 'premium'
       END AS faixa_preco
FROM order_items
LIMIT 8;
```

- As condições são testadas **em ordem**, e para na primeira verdadeira.
- Sem `ELSE`, o que não cair em nenhum `WHEN` vira `NULL`.
- Existe a forma curta, que compara um valor: `CASE order_status WHEN 'delivered' THEN 'Entregue' WHEN 'canceled' THEN 'Cancelado' ELSE 'Outro' END`.

CASE serve em qualquer lugar onde cabe uma expressão: `SELECT`, `WHERE`, `ORDER BY`, `GROUP BY` e dentro de agregações.

```sql
-- CASE no GROUP BY: pedidos por faixa de valor
SELECT CASE
           WHEN price < 50   THEN '1. até 50'
           WHEN price < 200  THEN '2. 50 a 200'
           WHEN price < 1000 THEN '3. 200 a 1000'
           ELSE '4. acima de 1000'
       END AS faixa,
       COUNT(*)          AS itens,
       ROUND(SUM(price), 2) AS receita
FROM order_items
GROUP BY 1
ORDER BY 1;
```

```sql
-- CASE no ORDER BY: ordem personalizada dos status
SELECT order_status, COUNT(*) AS pedidos
FROM orders
GROUP BY order_status
ORDER BY CASE order_status
             WHEN 'created'    THEN 1
             WHEN 'approved'   THEN 2
             WHEN 'invoiced'   THEN 3
             WHEN 'processing' THEN 4
             WHEN 'shipped'    THEN 5
             WHEN 'delivered'  THEN 6
             ELSE 7
         END;
```

## COALESCE, NULLIF, GREATEST e LEAST

- `COALESCE(a, b, c)`: devolve o primeiro valor **não nulo**.
- `NULLIF(a, b)`: devolve `NULL` se `a = b`, senão devolve `a`. Clássico pra evitar divisão por zero.
- `GREATEST(...)` / `LEAST(...)`: o maior / menor da lista (ignoram NULL).

```sql
SELECT product_id,
       COALESCE(product_category_name, 'sem_categoria') AS categoria
FROM products
WHERE product_category_name IS NULL
LIMIT 3;
```

```sql
-- divisão protegida: se o denominador for 0, o resultado vira NULL em vez de erro
SELECT payment_value,
       payment_installments,
       payment_value / NULLIF(payment_installments, 0) AS valor_parcela
FROM order_payments
WHERE payment_installments = 0;
```

```sql
SELECT order_id,
       GREATEST(order_delivered_carrier_date, order_approved_at) AS ultima_etapa_antes_entrega
FROM orders
LIMIT 3;
```

## Funções de texto

| Função | Exemplo | Resultado |
|---|---|---|
| `LOWER`, `UPPER` | `UPPER('sp')` | `SP` |
| `INITCAP` | `INITCAP('são paulo')` | `São Paulo` |
| `LENGTH` | `LENGTH('olist')` | `5` |
| `TRIM`, `LTRIM`, `RTRIM` | `TRIM('  a  ')` | `a` |
| `SUBSTRING` | `SUBSTRING('abcdef' FROM 2 FOR 3)` | `bcd` |
| `LEFT`, `RIGHT` | `LEFT('abcdef', 2)` | `ab` |
| `REPLACE` | `REPLACE('cama_mesa', '_', ' ')` | `cama mesa` |
| `\|\|`, `CONCAT` | `'a' \|\| 'b'` | `ab` |
| `SPLIT_PART` | `SPLIT_PART('a_b_c', '_', 2)` | `b` |
| `POSITION` | `POSITION('b' IN 'abc')` | `2` |
| `LPAD`, `RPAD` | `LPAD('123', 5, '0')` | `00123` |
| `REGEXP_REPLACE` | `REGEXP_REPLACE('a1b2', '[0-9]', '', 'g')` | `ab` |

```sql
SELECT DISTINCT
       product_category_name,
       INITCAP(REPLACE(product_category_name, '_', ' ')) AS nome_bonito,
       SPLIT_PART(product_category_name, '_', 1)         AS primeira_palavra
FROM products
WHERE product_category_name IS NOT NULL
ORDER BY 1
LIMIT 5;
```

> **`||` com NULL dá NULL; `CONCAT` ignora NULL.** `'Cidade: ' || NULL` é `NULL`, mas `CONCAT('Cidade: ', NULL)` é `'Cidade: '`.

**Um caso real do Olist:** o CEP foi carregado como inteiro, então perdeu o zero à esquerda (`01003` virou `1003`). Pra mostrar certo:

```sql
SELECT customer_zip_code_prefix                           AS como_esta,
       LPAD(customer_zip_code_prefix::text, 5, '0')       AS cep_corrigido
FROM customers
WHERE customer_zip_code_prefix < 10000
LIMIT 3;
```

## Funções numéricas

| Função | O que faz |
|---|---|
| `ROUND(x, n)` | arredonda com `n` casas |
| `CEIL(x)`, `FLOOR(x)` | arredonda pra cima / pra baixo |
| `TRUNC(x, n)` | corta as casas sem arredondar |
| `ABS(x)` | valor absoluto |
| `POWER(x, y)`, `SQRT(x)` | potência, raiz |
| `LN(x)`, `LOG(x)` | logaritmos |
| `RANDOM()` | número aleatório entre 0 e 1 |

> **`ROUND(x, n)` com casas decimais só existe pra `numeric`.** Com `double precision` (ex.: latitude) dá erro `function round(double precision, integer) does not exist`. Converta antes: `ROUND(geolocation_lat::numeric, 2)`.

```sql
SELECT geolocation_lat,
       ROUND(geolocation_lat::numeric, 2) AS lat_2_casas,
       FLOOR(geolocation_lat)             AS lat_inteira
FROM geolocation
LIMIT 3;
```

## Datas e horas (o mais usado em análise)

### Data e hora atuais

```sql
SELECT NOW()              AS agora,          -- timestamptz, início da transação
       CURRENT_DATE       AS hoje,
       CURRENT_TIMESTAMP  AS tambem_agora,
       clock_timestamp()  AS relogio_real;    -- muda a cada chamada
```

> **No Olist, "hoje" não é hoje.** Os dados vão de 2016 a 2018. Filtros como `NOW() - INTERVAL '30 days'` não trazem nada. Use a data máxima do dataset como referência: `(SELECT MAX(order_purchase_timestamp) FROM orders)`.

### DATE_TRUNC: arredondar pro início do período

```sql
SELECT order_purchase_timestamp,
       DATE_TRUNC('day',   order_purchase_timestamp) AS dia,
       DATE_TRUNC('week',  order_purchase_timestamp) AS semana,   -- começa na segunda
       DATE_TRUNC('month', order_purchase_timestamp) AS mes,
       DATE_TRUNC('quarter', order_purchase_timestamp) AS trimestre,
       DATE_TRUNC('year',  order_purchase_timestamp) AS ano
FROM orders
LIMIT 2;
```

É a base de qualquer série temporal: `GROUP BY DATE_TRUNC('month', ...)`.

### EXTRACT: pegar uma parte

```sql
SELECT order_purchase_timestamp,
       EXTRACT(YEAR    FROM order_purchase_timestamp) AS ano,
       EXTRACT(MONTH   FROM order_purchase_timestamp) AS mes,
       EXTRACT(DAY     FROM order_purchase_timestamp) AS dia,
       EXTRACT(HOUR    FROM order_purchase_timestamp) AS hora,
       EXTRACT(DOW     FROM order_purchase_timestamp) AS dia_semana,  -- 0 = domingo
       EXTRACT(QUARTER FROM order_purchase_timestamp) AS trimestre
FROM orders
LIMIT 2;
```

```sql
-- em que hora do dia as pessoas mais compram?
SELECT EXTRACT(HOUR FROM order_purchase_timestamp) AS hora,
       COUNT(*) AS pedidos
FROM orders
GROUP BY 1
ORDER BY pedidos DESC
LIMIT 5;
```

> **`DATE_TRUNC` x `EXTRACT(MONTH ...)`:** `DATE_TRUNC('month', ...)` separa janeiro de 2017 de janeiro de 2018. `EXTRACT(MONTH ...)` devolve só `1` pros dois e os mistura. Pra série temporal, use `DATE_TRUNC`. Pra sazonalidade ("qual mês do ano vende mais"), `EXTRACT`.

### Diferença entre datas e INTERVAL

- `date - date` = número de dias (inteiro).
- `timestamp - timestamp` = um `interval` (ex.: `8 days 03:12:44`).
- `timestamp + INTERVAL '...'` soma um período.

```sql
SELECT order_id,
       order_delivered_customer_date - order_purchase_timestamp              AS tempo_total,
       order_delivered_customer_date::date - order_purchase_timestamp::date  AS dias_inteiros,
       EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400
                                                                             AS dias_com_fracao
FROM orders
WHERE order_delivered_customer_date IS NOT NULL
LIMIT 3;
```

```sql
SELECT order_purchase_timestamp,
       order_purchase_timestamp + INTERVAL '7 days'           AS mais_7_dias,
       order_purchase_timestamp - INTERVAL '1 month'          AS menos_1_mes,
       order_purchase_timestamp + INTERVAL '2 hours 30 minutes' AS mais_2h30
FROM orders
LIMIT 2;
```

`AGE(a, b)` devolve a diferença "humana" em anos, meses e dias:

```sql
SELECT AGE('2018-08-29'::date, '2016-09-04'::date) AS periodo_do_dataset;
```

### A pegadinha da data estimada do Olist

A `order_estimated_delivery_date` sempre vem com hora `00:00:00`. Se você comparar timestamps, um pedido entregue às 15h **do dia estimado** conta como atrasado. Compare **datas**:

```sql
SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE order_delivered_customer_date > order_estimated_delivery_date)
             / COUNT(*), 2) AS atraso_comparando_timestamp,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_delivered_customer_date::date > order_estimated_delivery_date::date)
             / COUNT(*), 2) AS atraso_comparando_data
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;
```

### TO_CHAR: formatar datas e números

```sql
SELECT TO_CHAR(order_purchase_timestamp, 'DD/MM/YYYY HH24:MI') AS data_br,
       TO_CHAR(order_purchase_timestamp, 'YYYY-MM')            AS ano_mes,
       TO_CHAR(order_purchase_timestamp, 'TMDay')              AS dia_da_semana,
       TO_CHAR(1234567.891, 'FM9G999G999D00')                  AS numero_formatado
FROM orders
LIMIT 2;
```

O prefixo `TM` (em `TMDay`, `TMMonth`) usa o idioma configurado no servidor (`SHOW lc_time;`). Se aparecer `Monday` em vez de `segunda-feira`, o servidor está em inglês ou no locale `C`, que é o padrão de muitas instalações.

Formate só na **apresentação final**. Pra agrupar e ordenar, use `DATE_TRUNC`: `TO_CHAR` devolve texto, e texto ordena como texto.

### Construir datas

```sql
SELECT MAKE_DATE(2018, 1, 15)            AS data,
       MAKE_TIMESTAMP(2018, 1, 15, 14, 30, 0) AS momento,
       TO_DATE('15/01/2018', 'DD/MM/YYYY')  AS de_texto,
       DATE '2018-01-15'                    AS literal;
```

### generate_series: criar sequências

Gera uma linha por valor. Serve pra criar um **calendário** e mostrar meses sem venda (que um `GROUP BY` simplesmente omitiria).

```sql
SELECT generate_series(1, 5) AS n;
```

```sql
SELECT generate_series('2018-01-01'::date, '2018-06-01'::date, INTERVAL '1 month')::date AS mes;
```

```sql
-- calendário completo de 2017 com os pedidos de cada mês (mês sem pedido aparece com 0)
WITH calendario AS (
    SELECT generate_series('2017-01-01'::date, '2017-12-01'::date, INTERVAL '1 month')::date AS mes
),
pedidos AS (
    SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS mes, COUNT(*) AS qtd
    FROM orders
    GROUP BY 1
)
SELECT c.mes, COALESCE(p.qtd, 0) AS pedidos
FROM calendario c
LEFT JOIN pedidos p ON p.mes = c.mes
ORDER BY c.mes;
```

### Fusos horários

```sql
SELECT NOW()                                    AS agora_com_fuso,
       NOW() AT TIME ZONE 'America/Sao_Paulo'   AS hora_de_brasilia,
       NOW() AT TIME ZONE 'UTC'                 AS hora_utc;
```

Pra ver o fuso da sessão: `SHOW timezone;`.

# Agregação e agrupamento

## Funções de agregação

| Função | O que faz | NULL |
|---|---|---|
| `COUNT(*)` | conta linhas | conta todas |
| `COUNT(coluna)` | conta valores não nulos | ignora |
| `COUNT(DISTINCT coluna)` | conta valores distintos não nulos | ignora |
| `SUM`, `AVG` | soma, média | ignoram |
| `MIN`, `MAX` | menor, maior (funciona em datas e textos) | ignoram |
| `STRING_AGG(col, ', ')` | junta textos | ignora |
| `ARRAY_AGG(col)` | junta numa lista | inclui |
| `BOOL_AND`, `BOOL_OR` | todos verdadeiros / algum verdadeiro | ignoram |
| `STDDEV`, `VARIANCE` | desvio padrão, variância | ignoram |

```sql
SELECT COUNT(*)                    AS itens,
       COUNT(DISTINCT order_id)    AS pedidos,
       COUNT(DISTINCT product_id)  AS produtos,
       ROUND(SUM(price), 2)        AS receita,
       ROUND(AVG(price), 2)        AS preco_medio,
       MIN(price)                  AS menor_preco,
       MAX(price)                  AS maior_preco,
       ROUND(STDDEV(price), 2)     AS desvio_padrao
FROM order_items;
```

## COUNT: as três formas

```sql
SELECT COUNT(*)                          AS linhas,
       COUNT(product_category_name)       AS com_categoria,
       COUNT(DISTINCT product_category_name) AS categorias_distintas
FROM products;
```

> **`customer_id` não é pessoa.** No Olist ele muda a cada pedido. Pra contar clientes de verdade, use `COUNT(DISTINCT customer_unique_id)`.

```sql
SELECT COUNT(DISTINCT customer_id)        AS ids_de_cliente,
       COUNT(DISTINCT customer_unique_id) AS pessoas
FROM customers;
```

## GROUP BY

Junta as linhas com o mesmo valor e calcula a agregação **por grupo**.

```sql
SELECT customer_state,
       COUNT(*) AS clientes
FROM customers
GROUP BY customer_state
ORDER BY clientes DESC
LIMIT 5;
```

**A regra:** toda coluna do `SELECT` que **não** está dentro de uma agregação precisa estar no `GROUP BY`. Senão:

```text
ERROR: column "customers.customer_id" must appear in the GROUP BY clause
       or be used in an aggregate function
```

Agrupando por mais de uma coluna:

```sql
SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
       order_status,
       COUNT(*) AS pedidos
FROM orders
WHERE order_purchase_timestamp >= '2018-01-01'
GROUP BY 1, 2
ORDER BY 1, 3 DESC
LIMIT 8;
```

`GROUP BY 1, 2` usa as posições das colunas do `SELECT`. É prático, mas em consultas longas o nome explícito é mais legível. O Postgres também aceita o alias: `GROUP BY mes`.

## HAVING: filtrar grupos

`WHERE` filtra **linhas** antes de agrupar. `HAVING` filtra **grupos** depois.

```sql
-- vendedores com mais de 1000 itens vendidos
SELECT seller_id,
       COUNT(*)             AS itens,
       ROUND(SUM(price), 2) AS receita
FROM order_items
GROUP BY seller_id
HAVING COUNT(*) > 1000
ORDER BY receita DESC;
```

```sql
-- WHERE e HAVING juntos: categorias com receita acima de 500 mil, só pedidos entregues
SELECT p.product_category_name,
       ROUND(SUM(i.price), 2) AS receita
FROM order_items i
JOIN orders o   ON o.order_id = i.order_id
JOIN products p ON p.product_id = i.product_id
WHERE o.order_status = 'delivered'          -- filtra linhas
GROUP BY p.product_category_name
HAVING SUM(i.price) > 500000                -- filtra grupos
ORDER BY receita DESC;
```

> **Use `WHERE` sempre que puder.** Filtrar antes de agrupar é mais rápido: o banco agrega menos linhas. Deixe pro `HAVING` só o que depende da agregação.

## FILTER: agregação condicional

Exclusivo do Postgres (e do padrão SQL moderno). Calcula a agregação só sobre as linhas que passam na condição. É a forma mais limpa de fazer "pivot" e taxas.

```sql
SELECT DATE_TRUNC('month', order_purchase_timestamp)::date          AS mes,
       COUNT(*)                                                     AS pedidos,
       COUNT(*) FILTER (WHERE order_status = 'delivered')           AS entregues,
       COUNT(*) FILTER (WHERE order_status = 'canceled')            AS cancelados,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS taxa_cancel_pct
FROM orders
WHERE order_purchase_timestamp >= '2018-01-01'
GROUP BY 1
ORDER BY 1;
```

Em outros bancos, o equivalente é `SUM(CASE WHEN condição THEN 1 ELSE 0 END)`:

```sql
SELECT SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END) AS cancelados_com_case,
       COUNT(*) FILTER (WHERE order_status = 'canceled')          AS cancelados_com_filter
FROM orders;
```

## STRING_AGG e ARRAY_AGG

```sql
-- formas de pagamento usadas em cada pedido
SELECT order_id,
       STRING_AGG(payment_type, ' + ' ORDER BY payment_sequential) AS formas,
       COUNT(*)                                                     AS pagamentos
FROM order_payments
GROUP BY order_id
HAVING COUNT(*) > 2
ORDER BY pagamentos DESC
LIMIT 5;
```

```sql
SELECT customer_state,
       ARRAY_AGG(DISTINCT seller_state ORDER BY seller_state) AS estados_dos_vendedores
FROM order_items i
JOIN orders o    ON o.order_id = i.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN sellers s   ON s.seller_id = i.seller_id
WHERE customer_state = 'AC'
GROUP BY customer_state;
```

## Mediana, percentis e moda

A média é puxada por valores extremos. A **mediana** (percentil 50) não.

```sql
SELECT ROUND(AVG(price), 2)                                              AS media,
       PERCENTILE_CONT(0.5)  WITHIN GROUP (ORDER BY price)               AS mediana,
       PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY price)               AS p25,
       PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY price)               AS p75,
       PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY price)               AS p95,
       PERCENTILE_DISC(0.5)  WITHIN GROUP (ORDER BY price)               AS mediana_valor_real
FROM order_items;
```

- `PERCENTILE_CONT` interpola (pode dar um valor que não existe na tabela).
- `PERCENTILE_DISC` devolve um valor que existe.

```sql
-- forma de pagamento mais comum (moda) por estado
SELECT c.customer_state,
       MODE() WITHIN GROUP (ORDER BY pg.payment_type) AS pagamento_mais_comum
FROM order_payments pg
JOIN orders o    ON o.order_id = pg.order_id
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY c.customer_state
LIMIT 5;
```

## GROUPING SETS, ROLLUP e CUBE: subtotais

Calculam vários agrupamentos numa consulta só, como os subtotais de uma tabela dinâmica.

```sql
-- pedidos por ano e status, com subtotal por ano e total geral
SELECT EXTRACT(YEAR FROM order_purchase_timestamp) AS ano,
       order_status,
       COUNT(*) AS pedidos
FROM orders
WHERE order_status IN ('delivered', 'canceled')
GROUP BY ROLLUP (1, 2)
ORDER BY 1 NULLS LAST, 2 NULLS LAST;
```

As linhas com `NULL` são os subtotais. `ROLLUP (a, b)` gera `(a, b)`, `(a)` e `()`. `CUBE (a, b)` gera todas as combinações: `(a, b)`, `(a)`, `(b)` e `()`. `GROUPING SETS` deixa você escolher:

```sql
SELECT customer_state, customer_city, COUNT(*) AS clientes,
       GROUPING(customer_city) AS e_subtotal   -- 1 quando a linha é subtotal da cidade
FROM customers
WHERE customer_state IN ('AC', 'AP')
GROUP BY GROUPING SETS ((customer_state, customer_city), (customer_state))
ORDER BY customer_state, e_subtotal, clientes DESC
LIMIT 12;
```

`GROUPING(coluna)` devolve 1 quando a coluna foi "somada" naquela linha, o que ajuda a diferenciar um subtotal de um NULL de verdade nos dados.


# JOINs: combinando tabelas

## A ideia

Um JOIN junta linhas de duas tabelas que satisfazem uma condição, quase sempre a igualdade entre uma FK e uma PK.

```sql
SELECT o.order_id, o.order_status, c.customer_state, c.customer_city
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
LIMIT 5;
```

## Os tipos de JOIN

```text
INNER JOIN   só o que casa nos dois lados          A ∩ B
LEFT JOIN    tudo de A + o que casa de B           A inteira, B com NULL onde não casa
RIGHT JOIN   tudo de B + o que casa de A           (espelho do LEFT; raro)
FULL JOIN    tudo dos dois lados                   A ∪ B, NULL onde não casa
CROSS JOIN   toda combinação de A com B            |A| × |B| linhas
```

`JOIN` sozinho é `INNER JOIN`. `LEFT JOIN` é o mesmo que `LEFT OUTER JOIN`.

### INNER JOIN x LEFT JOIN no Olist

775 pedidos não têm nenhum item. O INNER JOIN os descarta; o LEFT JOIN os mantém, com as colunas de `order_items` nulas.

```sql
SELECT (SELECT COUNT(DISTINCT o.order_id)
        FROM orders o JOIN order_items i ON i.order_id = o.order_id)       AS com_inner_join,
       (SELECT COUNT(DISTINCT o.order_id)
        FROM orders o LEFT JOIN order_items i ON i.order_id = o.order_id)  AS com_left_join;
```

```sql
-- quais status têm pedidos sem item?
SELECT o.order_status, COUNT(*) AS pedidos_sem_item
FROM orders o
LEFT JOIN order_items i ON i.order_id = o.order_id
WHERE i.order_id IS NULL
GROUP BY o.order_status
ORDER BY pedidos_sem_item DESC;
```

### FULL JOIN

Útil pra comparar duas listas e ver o que existe só de um lado:

```sql
-- estados com clientes, com vendedores, ou com os dois
WITH cli AS (SELECT customer_state AS uf, COUNT(*) AS clientes   FROM customers GROUP BY 1),
     ven AS (SELECT seller_state   AS uf, COUNT(*) AS vendedores FROM sellers   GROUP BY 1)
SELECT COALESCE(cli.uf, ven.uf) AS uf, cli.clientes, ven.vendedores
FROM cli
FULL JOIN ven ON ven.uf = cli.uf
ORDER BY ven.vendedores NULLS FIRST
LIMIT 6;
```

### CROSS JOIN

Gera todas as combinações. Pouco usado sozinho, mas útil pra criar uma grade (por exemplo, todo estado × todo mês) antes de um LEFT JOIN, ou pra "colar" um valor único em todas as linhas:

```sql
-- participação de cada estado no total de clientes
SELECT c.customer_state,
       COUNT(*) AS clientes,
       ROUND(100.0 * COUNT(*) / t.total, 2) AS pct
FROM customers c
CROSS JOIN (SELECT COUNT(*) AS total FROM customers) t
GROUP BY c.customer_state, t.total
ORDER BY clientes DESC
LIMIT 5;
```

## Juntando várias tabelas

Cada JOIN acrescenta uma tabela. Pense em "partir de uma tabela e ir pendurando as outras":

```sql
SELECT o.order_id,
       c.customer_state,
       i.price,
       COALESCE(t.product_category_name_english, p.product_category_name) AS categoria,
       s.seller_state
FROM orders o
JOIN customers c     ON c.customer_id = o.customer_id
JOIN order_items i   ON i.order_id    = o.order_id
JOIN products p      ON p.product_id  = i.product_id
JOIN sellers s       ON s.seller_id   = i.seller_id
LEFT JOIN product_category_name_translation t
                     ON t.product_category_name = p.product_category_name
WHERE o.order_status = 'delivered'
LIMIT 5;
```

O `LEFT JOIN` na tradução é intencional: 13 produtos têm categoria sem tradução e mais 610 não têm categoria. Com `JOIN` comum, os itens desses produtos sumiriam da análise.

## USING e NATURAL JOIN

Quando a coluna tem o mesmo nome nas duas tabelas, `USING` encurta:

```sql
SELECT order_id, o.order_status, i.price
FROM orders o
JOIN order_items i USING (order_id)
LIMIT 3;
```

Com `USING`, a coluna aparece uma vez só e não precisa de prefixo (`order_id`, não `o.order_id`).

`NATURAL JOIN` junta por **todas** as colunas de mesmo nome, automaticamente. **Evite:** se alguém adicionar uma coluna com nome igual nas duas tabelas, a consulta muda de significado sem avisar.

## A armadilha da linha multiplicada (fan-out)

**É o erro mais caro em análise de dados.** Quando você junta uma tabela com **duas** tabelas "muitos" ao mesmo tempo, as linhas se multiplicam.

Um pedido com 2 itens e 3 pagamentos vira 2 × 3 = **6 linhas** no JOIN. Somar `price` nessas linhas conta cada item 3 vezes.

```sql
SELECT (SELECT ROUND(SUM(price), 2) FROM order_items)                   AS receita_correta,
       (SELECT ROUND(SUM(i.price), 2)
        FROM order_items i
        JOIN order_payments pg ON pg.order_id = i.order_id)             AS receita_inflada;
```

**Como evitar:** agregue cada tabela "muitos" **por pedido** numa CTE, e só depois junte. Assim cada lado tem uma linha por pedido.

```sql
WITH itens AS (
    SELECT order_id, SUM(price) AS receita, SUM(freight_value) AS frete, COUNT(*) AS qtd_itens
    FROM order_items
    GROUP BY order_id
),
pagamentos AS (
    SELECT order_id, SUM(payment_value) AS pago, COUNT(*) AS qtd_pagamentos
    FROM order_payments
    GROUP BY order_id
)
SELECT ROUND(SUM(i.receita), 2) AS receita,
       ROUND(SUM(i.frete), 2)   AS frete,
       ROUND(SUM(pg.pago), 2)   AS total_pago
FROM orders o
JOIN itens i        ON i.order_id  = o.order_id
JOIN pagamentos pg  ON pg.order_id = o.order_id;
```

> **Hábito que salva:** depois de cada JOIN, confira a contagem de linhas e se a chave que deveria ser única continua única (`COUNT(*)` x `COUNT(DISTINCT order_id)`). Se aumentou sem motivo, houve fan-out.

## Semi join e anti join: EXISTS e NOT EXISTS

- **Semi join:** "linhas de A que têm pelo menos um par em B", sem duplicar A. Use `EXISTS` (ou `IN`).
- **Anti join:** "linhas de A que **não** têm par em B". Use `NOT EXISTS` (ou `LEFT JOIN ... IS NULL`).

```sql
-- clientes (pessoas) que já pagaram com voucher
SELECT COUNT(DISTINCT c.customer_unique_id) AS pessoas_com_voucher
FROM customers c
WHERE EXISTS (
    SELECT 1
    FROM orders o
    JOIN order_payments pg ON pg.order_id = o.order_id
    WHERE o.customer_id = c.customer_id
      AND pg.payment_type = 'voucher'
);
```

```sql
-- pedidos sem nenhuma avaliação (três formas equivalentes)
SELECT COUNT(*) AS com_not_exists
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id);
```

```sql
SELECT COUNT(*) AS com_left_join
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.order_id IS NULL;
```

```sql
SELECT COUNT(*) AS com_not_in
FROM orders
WHERE order_id NOT IN (SELECT order_id FROM order_reviews);
```

> **`NOT IN` com NULL na subconsulta devolve zero linhas.** Se a subconsulta tiver um único `NULL`, `x NOT IN (...)` nunca é verdadeiro (o resultado de comparar com NULL é desconhecido). Aqui funciona porque `order_reviews.order_id` não tem nulos. **Prefira `NOT EXISTS`**, que não tem esse problema.

## Self join: a tabela com ela mesma

Junta uma tabela com outra cópia dela, com aliases diferentes. Útil pra comparar linhas da mesma tabela.

```sql
-- pares de produtos comprados no mesmo pedido
SELECT a.product_id AS produto_a,
       b.product_id AS produto_b,
       COUNT(*)     AS vezes_juntos
FROM order_items a
JOIN order_items b
  ON  b.order_id   = a.order_id
  AND b.product_id > a.product_id      -- evita (A,A) e conta (A,B) uma vez só
GROUP BY a.product_id, b.product_id
ORDER BY vezes_juntos DESC
LIMIT 5;
```

## JOIN com condição que não é igualdade

O `ON` aceita qualquer condição. Exemplo: classificar itens em faixas definidas numa tabela de referência.

```sql
WITH faixas (faixa, minimo, maximo) AS (
    VALUES ('barato', 0, 50), ('médio', 50, 200), ('caro', 200, 1000), ('premium', 1000, 1000000)
)
SELECT f.faixa, COUNT(*) AS itens, ROUND(AVG(i.price), 2) AS preco_medio
FROM order_items i
JOIN faixas f ON i.price >= f.minimo AND i.price < f.maximo
GROUP BY f.faixa, f.minimo
ORDER BY f.minimo;
```

`VALUES (...), (...)` cria uma tabela temporária dentro da própria consulta.

## LEFT JOIN + WHERE: a armadilha

Filtrar no `WHERE` uma coluna da tabela da **direita** de um LEFT JOIN o transforma num INNER JOIN, porque os NULL não passam no filtro.

```sql
-- Perde os pedidos sem avaliação (o WHERE elimina os NULL)
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.review_score = 5

-- Mantém todos os pedidos; só "casa" avaliações nota 5
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id AND r.review_score = 5
```

```sql
SELECT (SELECT COUNT(DISTINCT o.order_id) FROM orders o
        LEFT JOIN order_reviews r ON r.order_id = o.order_id
        WHERE r.review_score = 5)                               AS filtro_no_where,
       (SELECT COUNT(DISTINCT o.order_id) FROM orders o
        LEFT JOIN order_reviews r ON r.order_id = o.order_id AND r.review_score = 5) AS filtro_no_on;
```

## LATERAL: um JOIN que enxerga a linha atual

Uma subconsulta normal no `FROM` não pode referenciar as outras tabelas. Com `LATERAL`, pode: ela roda **pra cada linha** da tabela à esquerda. Ótimo pra "top N de cada coisa".

```sql
-- os 2 itens mais caros vendidos por cada um de 3 vendedores
SELECT s.seller_id, top.order_id, top.price
FROM (SELECT seller_id FROM sellers WHERE seller_state = 'SP' ORDER BY seller_id LIMIT 3) s
CROSS JOIN LATERAL (
    SELECT i.order_id, i.price
    FROM order_items i
    WHERE i.seller_id = s.seller_id
    ORDER BY i.price DESC
    LIMIT 2
) top
ORDER BY s.seller_id, top.price DESC;
```

Use `LEFT JOIN LATERAL (...) ON true` quando quiser manter as linhas da esquerda que não têm resultado.

# Subconsultas e CTEs

## Subconsulta escalar

Devolve **um único valor** e pode ir em qualquer lugar onde cabe um valor.

```sql
-- itens com preço acima da média geral
SELECT order_id, price
FROM order_items
WHERE price > (SELECT AVG(price) FROM order_items)
ORDER BY price
LIMIT 5;
```

```sql
-- quanto cada estado representa da receita total
SELECT c.customer_state,
       ROUND(SUM(i.price), 2) AS receita,
       ROUND(100 * SUM(i.price) / (SELECT SUM(price) FROM order_items), 2) AS pct_total
FROM order_items i
JOIN orders o    ON o.order_id = i.order_id
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY receita DESC
LIMIT 5;
```

## Subconsulta com IN

Devolve uma **lista de valores** (uma coluna).

```sql
-- pedidos que tiveram algum pagamento em boleto
SELECT COUNT(*) AS pedidos_com_boleto
FROM orders
WHERE order_id IN (SELECT order_id FROM order_payments WHERE payment_type = 'boleto');
```

## Subconsulta correlacionada

Referencia a consulta de fora e é avaliada (logicamente) uma vez por linha.

```sql
-- itens mais caros que a média do próprio pedido
SELECT i.order_id, i.order_item_id, i.price
FROM order_items i
WHERE i.price > (
    SELECT AVG(i2.price)
    FROM order_items i2
    WHERE i2.order_id = i.order_id      -- correlação com a consulta de fora
)
LIMIT 5;
```

Fica lenta em tabelas grandes, porque o cálculo se repete pra cada linha. Normalmente dá pra reescrever com uma window function (capítulo 7), que é mais rápida e mais legível:

```sql
SELECT order_id, order_item_id, price
FROM (
    SELECT order_id, order_item_id, price,
           AVG(price) OVER (PARTITION BY order_id) AS media_do_pedido
    FROM order_items
) t
WHERE price > media_do_pedido
LIMIT 5;
```

## Subconsulta no FROM (tabela derivada)

O resultado de uma consulta vira uma tabela temporária. Precisa de alias.

```sql
-- média de itens por pedido
SELECT ROUND(AVG(qtd), 2) AS itens_por_pedido,
       MAX(qtd)           AS maximo
FROM (
    SELECT order_id, COUNT(*) AS qtd
    FROM order_items
    GROUP BY order_id
) por_pedido;
```

Note a **média de uma média**: aqui faz sentido (média de itens por pedido). Mas cuidado ao tirar a média de percentuais ou médias de grupos de tamanhos diferentes: o resultado costuma ser diferente da média ponderada, que geralmente é o que você quer.

## CTE: WITH

Uma CTE (Common Table Expression) dá **nome** a uma subconsulta e a coloca no começo. A consulta fica legível de cima pra baixo, em etapas.

```sql
WITH receita_por_cliente AS (
    SELECT c.customer_unique_id,
           SUM(i.price) AS gasto
    FROM orders o
    JOIN customers c   ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT COUNT(*)                     AS clientes,
       ROUND(AVG(gasto), 2)         AS gasto_medio,
       COUNT(*) FILTER (WHERE gasto > (SELECT AVG(gasto) FROM receita_por_cliente)) AS acima_da_media
FROM receita_por_cliente;
```

### Várias CTEs encadeadas

Cada CTE pode usar as anteriores. Separe com vírgula e escreva `WITH` uma vez só.

```sql
WITH pedidos_entregues AS (
    SELECT order_id, customer_id, order_purchase_timestamp
    FROM orders
    WHERE order_status = 'delivered'
),
receita_por_pedido AS (
    SELECT order_id, SUM(price) AS receita
    FROM order_items
    GROUP BY order_id
),
mensal AS (
    SELECT DATE_TRUNC('month', pe.order_purchase_timestamp)::date AS mes,
           COUNT(*)                                              AS pedidos,
           SUM(rp.receita)                                       AS receita
    FROM pedidos_entregues pe
    JOIN receita_por_pedido rp ON rp.order_id = pe.order_id
    GROUP BY 1
)
SELECT mes, pedidos, ROUND(receita, 2) AS receita, ROUND(receita / pedidos, 2) AS ticket_medio
FROM mensal
WHERE mes >= '2018-01-01'
ORDER BY mes;
```

### Quando usar CTE, subconsulta ou view

| Use | Quando |
|---|---|
| Subconsulta | algo curto, usado uma vez (um `IN`, um valor escalar) |
| CTE | quebrar uma consulta longa em etapas legíveis, ou reutilizar um passo na mesma consulta |
| View | a mesma lógica vai ser usada em várias consultas ou painéis (capítulo 11) |

**Desempenho:** desde o PostgreSQL 12, CTEs simples são "dobradas" na consulta principal e otimizadas junto. Pra forçar que uma CTE seja calculada uma vez e guardada, use `WITH nome AS MATERIALIZED (...)`. Pra forçar o contrário, `NOT MATERIALIZED`.

## CTE recursiva

Uma CTE que referencia a si mesma. Tem duas partes unidas por `UNION ALL`: o **caso base** e o **passo recursivo**, que roda até não gerar mais linhas.

```sql
-- contar de 1 a 5
WITH RECURSIVE numeros AS (
    SELECT 1 AS n                 -- caso base
    UNION ALL
    SELECT n + 1 FROM numeros     -- passo recursivo
    WHERE n < 5                   -- condição de parada
)
SELECT n FROM numeros;
```

Exemplo com os dados: abrir um pagamento parcelado em uma linha por parcela.

```sql
WITH RECURSIVE parcelas AS (
    SELECT order_id, payment_installments AS total_parcelas,
           1 AS parcela,
           ROUND(payment_value / payment_installments, 2) AS valor
    FROM (SELECT * FROM order_payments
          WHERE payment_installments BETWEEN 2 AND 3
          ORDER BY order_id LIMIT 2) base
    UNION ALL
    SELECT order_id, total_parcelas, parcela + 1, valor
    FROM parcelas
    WHERE parcela < total_parcelas
)
SELECT * FROM parcelas ORDER BY order_id, parcela;
```

No dia a dia de analista, a recursão aparece mais com **hierarquias**: organograma (funcionário → gerente), categorias com subcategorias, indicações (quem indicou quem). O padrão é o mesmo: caso base = o topo, passo = "os filhos de quem já está na lista". Pra sequências de números e datas, `generate_series` é mais simples.

## Operações de conjunto: UNION, INTERSECT e EXCEPT

Combinam o resultado de duas consultas **com as mesmas colunas** (mesmo número e tipos compatíveis).

| Operação | Resultado |
|---|---|
| `UNION` | linhas das duas, **sem duplicatas** |
| `UNION ALL` | linhas das duas, **com duplicatas** (mais rápido) |
| `INTERSECT` | linhas que estão nas duas |
| `EXCEPT` | linhas da primeira que não estão na segunda |

```sql
-- estados com clientes mas sem nenhum vendedor
SELECT customer_state AS uf FROM customers
EXCEPT
SELECT seller_state FROM sellers
ORDER BY uf;
```

```sql
-- estados que têm clientes E vendedores
SELECT COUNT(*) AS estados_com_os_dois
FROM (
    SELECT customer_state FROM customers
    INTERSECT
    SELECT seller_state FROM sellers
) t;
```

```sql
-- empilhar dois resumos na mesma tabela
SELECT 'clientes' AS tipo, customer_state AS uf, COUNT(*) AS qtd FROM customers WHERE customer_state = 'SP' GROUP BY 2
UNION ALL
SELECT 'vendedores', seller_state, COUNT(*) FROM sellers WHERE seller_state = 'SP' GROUP BY 2;
```

> **Prefira `UNION ALL`** quando você sabe que não há duplicatas, ou quando quer mantê-las. O `UNION` precisa ordenar ou fazer hash pra remover duplicatas, o que custa tempo.

O `ORDER BY` vale pro resultado final e vai no fim, depois da última consulta.

# Window functions

## O que são

Uma window function calcula um valor **olhando um conjunto de linhas relacionadas** (a "janela"), mas **sem juntar as linhas** como o `GROUP BY` faz. Cada linha continua no resultado e ganha uma coluna nova.

```text
GROUP BY:        100 linhas  →  1 linha por grupo
Window function: 100 linhas  →  100 linhas, cada uma com o valor do seu grupo
```

```sql
-- cada item, com o total e a média do seu pedido ao lado
SELECT order_id, order_item_id, price,
       SUM(price) OVER (PARTITION BY order_id)           AS total_do_pedido,
       ROUND(AVG(price) OVER (PARTITION BY order_id), 2) AS media_do_pedido,
       COUNT(*)   OVER (PARTITION BY order_id)           AS itens_no_pedido
FROM order_items
WHERE order_id IN (SELECT order_id FROM order_items GROUP BY order_id HAVING COUNT(*) = 3 LIMIT 2)
ORDER BY order_id, order_item_id;
```

## A sintaxe

```sql
funcao(...) OVER (
    PARTITION BY coluna_do_grupo     -- opcional: separa em grupos (sem isso, a tabela toda é um grupo)
    ORDER BY coluna_de_ordem         -- opcional: ordem dentro do grupo
    ROWS BETWEEN ... AND ...         -- opcional: quais linhas entram no cálculo (o "frame")
)
```

- `OVER ()` vazio: a janela é o resultado inteiro.
- `PARTITION BY`: como um `GROUP BY`, mas sem colapsar as linhas.
- `ORDER BY` dentro do `OVER`: define a ordem pra funções como `ROW_NUMBER`, `LAG` e somas acumuladas.

## Funções de ranking

| Função | Empates | Exemplo com valores 10, 20, 20, 30 |
|---|---|---|
| `ROW_NUMBER()` | números diferentes, sem repetir | 1, 2, 3, 4 |
| `RANK()` | mesmo número, **pula** o seguinte | 1, 2, 2, 4 |
| `DENSE_RANK()` | mesmo número, **não pula** | 1, 2, 2, 3 |
| `NTILE(n)` | divide em `n` grupos de tamanho parecido | quartis, decis |

```sql
WITH receita AS (
    SELECT customer_state, ROUND(SUM(price), 0) AS receita
    FROM order_items i
    JOIN orders o    ON o.order_id = i.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    GROUP BY customer_state
)
SELECT customer_state, receita,
       ROW_NUMBER() OVER (ORDER BY receita DESC) AS row_number,
       RANK()       OVER (ORDER BY receita DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY receita DESC) AS dense_rank,
       NTILE(4)     OVER (ORDER BY receita DESC) AS quartil
FROM receita
ORDER BY receita DESC
LIMIT 8;
```

## Top N por grupo

O padrão mais pedido em teste técnico: "as 3 categorias que mais vendem **em cada estado**".

```sql
WITH vendas AS (
    SELECT c.customer_state,
           p.product_category_name,
           SUM(i.price) AS receita
    FROM order_items i
    JOIN orders o    ON o.order_id = i.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN products p  ON p.product_id = i.product_id
    WHERE p.product_category_name IS NOT NULL
    GROUP BY 1, 2
),
ranqueado AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY receita DESC) AS posicao
    FROM vendas
)
SELECT customer_state, posicao, product_category_name, ROUND(receita, 2) AS receita
FROM ranqueado
WHERE posicao <= 3
  AND customer_state IN ('SP', 'RJ')
ORDER BY customer_state, posicao;
```

Por que a CTE? Porque **window functions não podem ir no `WHERE`**: elas são calculadas depois dele. Calcule numa etapa, filtre na seguinte.

> **`ROW_NUMBER` ou `RANK`?** Com `ROW_NUMBER`, empates recebem posições diferentes de forma arbitrária, e você ganha sempre exatamente N linhas. Com `RANK`/`DENSE_RANK`, empatados ficam juntos, e o "top 3" pode trazer 4 linhas. Escolha conforme a pergunta e diga qual escolheu.

## Remover duplicatas mantendo uma linha

```sql
-- uma avaliação por pedido: a respondida mais recentemente
WITH ordenado AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY order_id
                              ORDER BY review_answer_timestamp DESC) AS rn
    FROM order_reviews
)
SELECT COUNT(*) AS avaliacoes_antes,
       COUNT(*) FILTER (WHERE rn = 1) AS avaliacoes_depois
FROM ordenado;
```

É a versão portátil (funciona em qualquer banco) do `DISTINCT ON` do capítulo 2.

## LAG e LEAD: a linha anterior e a seguinte

- `LAG(col, n, padrao)`: valor de `n` linhas **antes** (padrão `n` = 1).
- `LEAD(col, n, padrao)`: valor de `n` linhas **depois**.

```sql
-- receita mensal com o mês anterior e o crescimento
WITH mensal AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes,
           SUM(i.price) AS receita
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
),
com_anterior AS (
    SELECT mes, receita,
           LAG(receita) OVER (ORDER BY mes) AS mes_anterior
    FROM mensal
)
SELECT mes,
       ROUND(receita, 2)                                         AS receita,
       ROUND(mes_anterior, 2)                                    AS mes_anterior,
       ROUND(100.0 * (receita - mes_anterior) / mes_anterior, 1) AS crescimento_pct
FROM com_anterior
WHERE mes BETWEEN '2017-06-01' AND '2018-06-01'     -- filtra DEPOIS do LAG
ORDER BY mes;
```

> **Filtre o período depois do LAG, nunca no mesmo SELECT.** O `WHERE` roda antes das window functions. Se você filtrar `mes >= '2017-06-01'` no mesmo `SELECT` em que calcula o `LAG`, o banco descarta maio antes de calcular, e junho fica sem mês anterior. Calcule o `LAG` numa CTE e filtre na consulta de fora, como acima.

```sql
-- tempo entre uma compra e a próxima, por pessoa
SELECT c.customer_unique_id,
       o.order_purchase_timestamp,
       LEAD(o.order_purchase_timestamp) OVER (PARTITION BY c.customer_unique_id
                                              ORDER BY o.order_purchase_timestamp) AS proxima_compra
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE c.customer_unique_id IN (
    SELECT customer_unique_id FROM customers GROUP BY 1 HAVING COUNT(*) >= 3 ORDER BY 1 LIMIT 2
)
ORDER BY 1, 2;
```

## Agregações acumuladas e móveis

Com `ORDER BY` dentro do `OVER`, `SUM` vira soma **acumulada** e `AVG` pode virar média **móvel**.

```sql
WITH mensal AS (
    SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
           COUNT(*) AS pedidos
    FROM orders
    WHERE order_purchase_timestamp >= '2017-01-01'
      AND order_purchase_timestamp <  '2018-09-01'
    GROUP BY 1
)
SELECT mes,
       pedidos,
       SUM(pedidos) OVER (ORDER BY mes)                                  AS acumulado,
       ROUND(AVG(pedidos) OVER (ORDER BY mes
                                ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS media_movel_3m,
       SUM(pedidos) OVER (PARTITION BY EXTRACT(YEAR FROM mes) ORDER BY mes) AS acumulado_no_ano
FROM mensal
ORDER BY mes;
```

## O frame: quais linhas entram no cálculo

O frame define, pra cada linha, o pedaço da janela usado no cálculo.

```text
ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW     do começo até a linha atual (acumulado)
ROWS BETWEEN 2 PRECEDING AND CURRENT ROW             a atual e as 2 anteriores (móvel de 3)
ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING             a anterior, a atual e a seguinte
ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING   a partição inteira
```

**O padrão quando há `ORDER BY` no `OVER`** é `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. `RANGE` considera **empates no ORDER BY** como a mesma posição: linhas com o mesmo valor entram juntas. `ROWS` conta linha a linha. Quando a coluna de ordem tem valores repetidos, os dois dão resultados diferentes. Na dúvida, escreva `ROWS` explicitamente.

## FIRST_VALUE, LAST_VALUE e NTH_VALUE

```sql
WITH mensal AS (
    SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS mes, COUNT(*) AS pedidos
    FROM orders
    WHERE order_purchase_timestamp >= '2018-01-01' AND order_purchase_timestamp < '2018-09-01'
    GROUP BY 1
)
SELECT mes, pedidos,
       FIRST_VALUE(pedidos) OVER (ORDER BY mes)                          AS primeiro_mes,
       LAST_VALUE(pedidos)  OVER (ORDER BY mes)                          AS last_value_errado,
       LAST_VALUE(pedidos)  OVER (ORDER BY mes
                                  ROWS BETWEEN UNBOUNDED PRECEDING
                                           AND UNBOUNDED FOLLOWING)       AS last_value_certo
FROM mensal
ORDER BY mes;
```

> **`LAST_VALUE` com o frame padrão devolve a própria linha**, porque o frame padrão termina na linha atual. Pra pegar o último da partição, declare o frame até `UNBOUNDED FOLLOWING`, ou use `FIRST_VALUE` com a ordem invertida.

## Percentual do total e do grupo

`SUM(...) OVER ()` dá o total geral em cada linha. Dividindo, você tem a participação.

```sql
SELECT order_status,
       COUNT(*) AS pedidos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_do_total
FROM orders
GROUP BY order_status
ORDER BY pedidos DESC;
```

Repare em `SUM(COUNT(*)) OVER ()`: uma window function **sobre uma agregação**. Funciona porque as windows são calculadas depois do `GROUP BY`.

```sql
-- participação de cada forma de pagamento dentro de cada ano
SELECT EXTRACT(YEAR FROM o.order_purchase_timestamp) AS ano,
       pg.payment_type,
       COUNT(*) AS pagamentos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY EXTRACT(YEAR FROM o.order_purchase_timestamp)), 1) AS pct_no_ano
FROM order_payments pg
JOIN orders o ON o.order_id = pg.order_id
GROUP BY 1, 2
ORDER BY 1, 3 DESC;
```

## PERCENT_RANK e CUME_DIST

- `PERCENT_RANK()`: posição relativa de 0 a 1.
- `CUME_DIST()`: fração de linhas com valor menor ou igual.

```sql
SELECT seller_id, receita,
       ROUND(PERCENT_RANK() OVER (ORDER BY receita)::numeric, 3) AS percent_rank,
       ROUND(CUME_DIST()    OVER (ORDER BY receita)::numeric, 3) AS cume_dist
FROM (SELECT seller_id, SUM(price) AS receita FROM order_items GROUP BY seller_id) t
ORDER BY receita DESC
LIMIT 5;
```

## WINDOW: nomear a janela

Quando várias colunas usam a mesma janela, nomeie uma vez:

```sql
SELECT order_id, order_item_id, price,
       SUM(price)   OVER w AS total_pedido,
       MAX(price)   OVER w AS item_mais_caro,
       ROW_NUMBER() OVER (w ORDER BY price DESC) AS posicao_no_pedido
FROM order_items
WINDOW w AS (PARTITION BY order_id)
ORDER BY order_id, posicao_no_pedido
LIMIT 6;
```

# Padrões de análise

Este capítulo junta as técnicas anteriores nas consultas que um analista escreve toda semana. Todas usam o Olist e podem ir direto pro seu projeto, depois de você ajustar as decisões (status considerados, período, definição de receita).

## Receita, pedidos e ticket médio por mês

```sql
WITH itens_por_pedido AS (
    SELECT order_id, SUM(price) AS receita
    FROM order_items
    GROUP BY order_id
)
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes,
       COUNT(*)                                              AS pedidos,
       ROUND(SUM(ip.receita), 2)                             AS receita,
       ROUND(SUM(ip.receita) / COUNT(*), 2)                  AS ticket_medio
FROM orders o
JOIN itens_por_pedido ip ON ip.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp <  '2018-09-01'
GROUP BY 1
ORDER BY 1;
```

**Decisões embutidas:** receita = soma de `price` (sem frete), só pedidos `delivered`, período cortado pra excluir meses com poucos dados nas pontas. Escreva essas três frases no README.

## Crescimento mês a mês (MoM) e ano contra ano (YoY)

```sql
WITH mensal AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes,
           SUM(i.price) AS receita
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
),
comparacoes AS (
    SELECT mes, receita,
           LAG(receita, 1)  OVER (ORDER BY mes) AS mes_anterior,
           LAG(receita, 12) OVER (ORDER BY mes) AS mesmo_mes_ano_anterior
    FROM mensal
)
SELECT mes,
       ROUND(receita, 0)                                        AS receita,
       ROUND(100.0 * (receita / mes_anterior - 1), 1)           AS mom_pct,
       ROUND(100.0 * (receita / mesmo_mes_ano_anterior - 1), 1) AS yoy_pct
FROM comparacoes
WHERE mes BETWEEN '2018-01-01' AND '2018-08-01'
ORDER BY mes;
```

> `LAG(receita, 12)` só funciona como "mesmo mês do ano anterior" se **não faltar nenhum mês** na série. Se houver buracos, faça o LEFT JOIN com um calendário (`generate_series`) antes, ou junte a tabela com ela mesma por `mes - INTERVAL '1 year'`.

## Participação e curva ABC (Pareto)

"Poucos produtos fazem a maior parte da receita?" A curva ABC classifica: **A** = produtos que somam os primeiros 80% da receita, **B** = os próximos 15%, **C** = os 5% finais.

```sql
WITH receita AS (
    SELECT product_id, SUM(price) AS receita
    FROM order_items
    GROUP BY product_id
),
acumulado AS (
    SELECT product_id, receita,
           SUM(receita) OVER (ORDER BY receita DESC
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / SUM(receita) OVER () AS pct_acumulado
    FROM receita
)
SELECT CASE WHEN pct_acumulado <= 0.80 THEN 'A'
            WHEN pct_acumulado <= 0.95 THEN 'B'
            ELSE 'C' END                              AS classe,
       COUNT(*)                                       AS produtos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_produtos,
       ROUND(SUM(receita), 0)                         AS receita
FROM acumulado
GROUP BY 1
ORDER BY 1;
```

## Comparar cada item com a média do grupo

```sql
-- estados cujo ticket médio está acima da média nacional
WITH por_pedido AS (
    SELECT o.order_id, c.customer_state, SUM(i.price) AS receita
    FROM orders o
    JOIN customers c   ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1, 2
),
por_estado AS (
    SELECT customer_state, COUNT(*) AS pedidos, AVG(receita) AS ticket
    FROM por_pedido
    GROUP BY 1
)
SELECT customer_state,
       pedidos,
       ROUND(ticket, 2)                                      AS ticket_medio,
       ROUND(ticket - (SELECT AVG(receita) FROM por_pedido), 2) AS diferenca_da_media_nacional
FROM por_estado
ORDER BY ticket_medio DESC
LIMIT 6;
```

A média nacional vem de `por_pedido` (todos os pedidos), e não da média dos estados. Tirar a média das médias dos estados daria o mesmo peso pro Acre e pra São Paulo.

## Atraso x nota de avaliação

```sql
WITH avaliacao AS (               -- uma avaliação por pedido (a mais recente)
    SELECT DISTINCT ON (order_id) order_id, review_score
    FROM order_reviews
    ORDER BY order_id, review_answer_timestamp DESC
),
entregas AS (
    SELECT o.order_id,
           o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date AS dias_de_atraso
    FROM orders o
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT CASE
           WHEN e.dias_de_atraso <= 0  THEN '1. no prazo'
           WHEN e.dias_de_atraso <= 7  THEN '2. 1 a 7 dias'
           WHEN e.dias_de_atraso <= 14 THEN '3. 8 a 14 dias'
           ELSE '4. mais de 14 dias'
       END                          AS faixa_atraso,
       COUNT(*)                     AS pedidos,
       ROUND(AVG(a.review_score), 2) AS nota_media,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a.review_score <= 2) / COUNT(*), 1) AS pct_notas_1_ou_2
FROM entregas e
JOIN avaliacao a ON a.order_id = e.order_id
GROUP BY 1
ORDER BY 1;
```

Isso mostra **associação**, não causa. Atraso e nota baixa andam juntos, mas pode haver outros fatores (região, categoria, vendedor). Diga isso nas conclusões.

## Coorte de retenção

Agrupa os clientes pelo **mês da primeira compra** (a coorte) e acompanha quantos voltam a comprar nos meses seguintes.

```sql
WITH compras AS (
    SELECT c.customer_unique_id,
           DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
),
primeira AS (
    SELECT customer_unique_id, MIN(mes) AS coorte
    FROM compras
    GROUP BY 1
),
atividade AS (
    SELECT DISTINCT
           p.coorte,
           c.customer_unique_id,
           (EXTRACT(YEAR FROM c.mes) - EXTRACT(YEAR FROM p.coorte)) * 12
         + (EXTRACT(MONTH FROM c.mes) - EXTRACT(MONTH FROM p.coorte)) AS mes_relativo
    FROM compras c
    JOIN primeira p ON p.customer_unique_id = c.customer_unique_id
)
SELECT coorte,
       mes_relativo,
       COUNT(*) AS clientes_ativos,
       ROUND(100.0 * COUNT(*)
             / FIRST_VALUE(COUNT(*)) OVER (PARTITION BY coorte ORDER BY mes_relativo), 2) AS retencao_pct
FROM atividade
WHERE coorte BETWEEN '2017-01-01' AND '2017-03-01'
  AND mes_relativo <= 3
GROUP BY coorte, mes_relativo
ORDER BY coorte, mes_relativo;
```

- `mes_relativo = 0` é o mês da primeira compra (100% da coorte, por definição).
- No Olist a retenção é muito baixa (a maioria compra uma vez só). **Isso é um achado, não um erro.**
- Pra montar a matriz de coorte (meses relativos nas colunas), use `FILTER` como no pivot abaixo, ou monte a matriz no Power BI/Metabase.

## Taxa de recompra em até 90 dias

```sql
WITH compras AS (
    SELECT c.customer_unique_id,
           o.order_purchase_timestamp AS compra,
           LEAD(o.order_purchase_timestamp) OVER (PARTITION BY c.customer_unique_id
                                                  ORDER BY o.order_purchase_timestamp) AS proxima,
           ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id
                              ORDER BY o.order_purchase_timestamp) AS n_compra
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
)
SELECT COUNT(*)                                                         AS clientes,
       COUNT(*) FILTER (WHERE proxima <= compra + INTERVAL '90 days')    AS voltaram_em_90_dias,
       ROUND(100.0 * COUNT(*) FILTER (WHERE proxima <= compra + INTERVAL '90 days')
             / COUNT(*), 2)                                             AS taxa_recompra_90d_pct
FROM compras
WHERE n_compra = 1
  AND compra < (SELECT MAX(order_purchase_timestamp) FROM orders) - INTERVAL '90 days';
```

O último filtro exclui clientes cuja primeira compra foi há menos de 90 dias do fim dos dados. Eles ainda **não tiveram tempo** de voltar, e incluí-los puxaria a taxa pra baixo injustamente. Esse tipo de cuidado ("janela de observação") é ótimo de mencionar em entrevista.

## Segmentação RFM

**R**ecência (há quanto tempo comprou), **F**requência (quantas vezes), **M**onetário (quanto gastou). Cada cliente ganha uma nota de 1 a 5 em cada dimensão.

```sql
WITH base AS (
    SELECT c.customer_unique_id,
           MAX(o.order_purchase_timestamp) AS ultima_compra,
           COUNT(DISTINCT o.order_id)      AS frequencia,
           SUM(i.price)                    AS monetario
    FROM orders o
    JOIN customers c   ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
),
notas AS (
    SELECT *,
           NTILE(5) OVER (ORDER BY ultima_compra) AS r,   -- mais recente = 5
           NTILE(5) OVER (ORDER BY frequencia)    AS f,
           NTILE(5) OVER (ORDER BY monetario)     AS m
    FROM base
)
SELECT CASE
           WHEN r >= 4 AND m >= 4 THEN 'campeões'
           WHEN r >= 4            THEN 'recentes'
           WHEN r <= 2 AND m >= 4 THEN 'em risco (gastavam bem)'
           WHEN r <= 2            THEN 'perdidos'
           ELSE 'intermediários'
       END                       AS segmento,
       COUNT(*)                  AS clientes,
       ROUND(AVG(monetario), 2)  AS gasto_medio
FROM notas
GROUP BY 1
ORDER BY clientes DESC;
```

> No Olist quase todo mundo tem frequência 1, então o `NTILE` da frequência separa clientes empatados de forma arbitrária. Por isso a segmentação acima usa só R e M. Perceber que uma métrica não discrimina bem e adaptar é exatamente o tipo de raciocínio que vale mostrar.

## Pivot: transformar linhas em colunas

```sql
SELECT EXTRACT(YEAR FROM o.order_purchase_timestamp)                   AS ano,
       COUNT(*) FILTER (WHERE pg.payment_type = 'credit_card')         AS cartao_credito,
       COUNT(*) FILTER (WHERE pg.payment_type = 'boleto')              AS boleto,
       COUNT(*) FILTER (WHERE pg.payment_type = 'voucher')             AS voucher,
       COUNT(*) FILTER (WHERE pg.payment_type = 'debit_card')          AS cartao_debito
FROM order_payments pg
JOIN orders o ON o.order_id = pg.order_id
GROUP BY 1
ORDER BY 1;
```

O Postgres também tem a função `crosstab` (extensão `tablefunc`), mas o `FILTER` resolve a maioria dos casos sem extensão e é mais fácil de ler.

## Funil de status

```sql
WITH contagem AS (
    SELECT order_status, COUNT(*) AS pedidos
    FROM orders
    GROUP BY order_status
)
SELECT order_status,
       pedidos,
       ROUND(100.0 * pedidos / SUM(pedidos) OVER (), 2) AS pct,
       SUM(pedidos) OVER (ORDER BY pedidos DESC
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS acumulado
FROM contagem
ORDER BY pedidos DESC;
```

## Primeiro e último evento por entidade

```sql
-- primeira e última venda de cada vendedor, e há quantos dias está ativo
SELECT seller_id,
       MIN(shipping_limit_date)::date                              AS primeira_venda,
       MAX(shipping_limit_date)::date                              AS ultima_venda,
       MAX(shipping_limit_date)::date - MIN(shipping_limit_date)::date AS dias_ativo,
       COUNT(DISTINCT order_id)                                    AS pedidos
FROM order_items
GROUP BY seller_id
ORDER BY pedidos DESC
LIMIT 5;
```

## Concentração: quantos vendedores fazem metade da receita?

```sql
WITH receita AS (
    SELECT seller_id, SUM(price) AS receita FROM order_items GROUP BY seller_id
),
acumulado AS (
    SELECT seller_id, receita,
           ROW_NUMBER() OVER (ORDER BY receita DESC) AS posicao,
           SUM(receita) OVER (ORDER BY receita DESC ROWS UNBOUNDED PRECEDING)
             / SUM(receita) OVER () AS pct_acumulado
    FROM receita
)
SELECT MIN(posicao)                                  AS vendedores_para_50pct,
       (SELECT COUNT(*) FROM receita)                AS total_vendedores,
       ROUND(100.0 * MIN(posicao) / (SELECT COUNT(*) FROM receita), 1) AS pct_dos_vendedores
FROM acumulado
WHERE pct_acumulado >= 0.5;
```

`ROWS UNBOUNDED PRECEDING` é a forma curta de `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.

## Encontrar dados suspeitos (checagens de qualidade)

Consultas que **deveriam devolver zero**. Se devolverem algo, você achou um problema pra documentar.

```sql
SELECT 'entrega antes da compra'          AS checagem,
       COUNT(*) AS casos
FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp
UNION ALL
SELECT 'entregue sem data de entrega',
       COUNT(*) FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL
UNION ALL
SELECT 'não entregue com data de entrega',
       COUNT(*) FROM orders WHERE order_status <> 'delivered' AND order_delivered_customer_date IS NOT NULL
UNION ALL
SELECT 'item com preço zero ou negativo',
       COUNT(*) FROM order_items WHERE price <= 0
UNION ALL
SELECT 'pagamento com 0 parcelas',
       COUNT(*) FROM order_payments WHERE payment_installments = 0
UNION ALL
SELECT 'pedido com mais de uma avaliação',
       COUNT(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'pago diferente de itens + frete (> R$ 1)',
       COUNT(*) FROM (
           SELECT i.order_id
           FROM (SELECT order_id, SUM(price + freight_value) AS devido FROM order_items GROUP BY 1) i
           JOIN (SELECT order_id, SUM(payment_value) AS pago FROM order_payments GROUP BY 1) pg
             ON pg.order_id = i.order_id
           WHERE ABS(i.devido - pg.pago) > 1
       ) t;
```

Cada linha dessa consulta vira um parágrafo no `docs/qualidade-dos-dados.md`: o que é, quantos casos, e o que você decidiu fazer.


# Criando estruturas (DDL)

DDL (*Data Definition Language*) são os comandos que criam e alteram a **estrutura**: tabelas, colunas, chaves, schemas. Como analista você usa menos, mas precisa saber ler um esquema e criar tabelas auxiliares (metas, de-para, calendário).

> Os exemplos deste capítulo e do próximo criam tabelas **temporárias** (`CREATE TEMP TABLE`), que somem quando você sai do `psql`. Assim você pode testar sem mexer nas tabelas do projeto.

## CREATE TABLE

```sql
CREATE TEMP TABLE metas_mensais (
    mes            date          PRIMARY KEY,
    meta_receita   numeric(12,2) NOT NULL CHECK (meta_receita > 0),
    responsavel    text,
    criado_em      timestamptz   NOT NULL DEFAULT now()
);
```

## Constraints (restrições)

Regras que o banco garante. Nenhum dado que viole uma delas entra.

| Constraint | O que garante |
|---|---|
| `PRIMARY KEY` | valor único e não nulo; identifica a linha |
| `FOREIGN KEY ... REFERENCES` | o valor existe na tabela referenciada |
| `UNIQUE` | não há valores repetidos (NULL pode repetir) |
| `NOT NULL` | a coluna sempre tem valor |
| `CHECK (condição)` | a condição é verdadeira |
| `DEFAULT valor` | valor usado quando o INSERT não informa a coluna |

```sql
CREATE TEMP TABLE campanhas (
    campanha_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome         text    NOT NULL UNIQUE,
    inicio       date    NOT NULL,
    fim          date    NOT NULL,
    desconto_pct numeric(5,2) CHECK (desconto_pct BETWEEN 0 AND 100),
    CHECK (fim >= inicio)                       -- constraint de tabela (usa duas colunas)
);

CREATE TEMP TABLE campanha_estados (
    campanha_id integer REFERENCES campanhas (campanha_id) ON DELETE CASCADE,
    uf          char(2) NOT NULL,
    PRIMARY KEY (campanha_id, uf)               -- chave composta
);
```

- `GENERATED ALWAYS AS IDENTITY` cria um número automático (1, 2, 3...). É o substituto moderno do `serial`.
- `ON DELETE CASCADE`: ao apagar a campanha, as linhas filhas são apagadas junto. Outras opções: `RESTRICT` (padrão: impede apagar o pai se houver filhos) e `SET NULL`.

## Chave natural x chave substituta

- **Natural:** um dado do negócio que já é único (`order_id`, CPF, código do produto).
- **Substituta (surrogate):** um número sem significado, gerado pelo banco (`IDENTITY`).

Use substituta quando a natural pode mudar, é composta demais ou não existe. No Olist, as chaves são naturais (os IDs vêm do sistema de origem).

## ALTER TABLE

```sql
CREATE TEMP TABLE teste_alter (id integer PRIMARY KEY, nome text);

ALTER TABLE teste_alter ADD COLUMN uf char(2);
ALTER TABLE teste_alter ADD COLUMN ativo boolean NOT NULL DEFAULT true;
ALTER TABLE teste_alter RENAME COLUMN nome TO nome_completo;
ALTER TABLE teste_alter ALTER COLUMN nome_completo SET NOT NULL;
ALTER TABLE teste_alter ALTER COLUMN uf TYPE varchar(2);
ALTER TABLE teste_alter ADD CONSTRAINT uf_maiuscula CHECK (uf = UPPER(uf));
ALTER TABLE teste_alter DROP COLUMN ativo;
ALTER TABLE teste_alter RENAME TO teste_alterada;
```

Adicionar uma FK numa tabela que já existe (o caso da tradução de categorias, que ficou de fora do esquema do projeto):

```sql
ALTER TABLE products
    ADD CONSTRAINT fk_products_categoria
    FOREIGN KEY (product_category_name)
    REFERENCES product_category_name_translation (product_category_name);
```

Se algum valor violar a regra, o comando falha e nada é alterado. No Olist ele falha, porque 2 categorias não têm tradução.

## DROP e TRUNCATE

```sql
DROP TABLE IF EXISTS tabela;            -- apaga a tabela (estrutura + dados)
DROP TABLE tabela CASCADE;              -- apaga também o que depende dela (views, FKs)
TRUNCATE TABLE tabela;                  -- apaga todos os dados, mantém a estrutura (rápido)
TRUNCATE TABLE tabela RESTART IDENTITY; -- e reinicia os contadores IDENTITY
```

> `DROP` e `TRUNCATE` não pedem confirmação. Fora de uma transação, não há "desfazer". Confira o nome do banco e da tabela antes.

## Schemas: pastas dentro do banco

Um banco pode ter vários **schemas** (como pastas). O padrão é `public`. Em projetos de dados, é comum separar camadas:

```sql
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE VIEW analytics.pedidos_entregues AS
SELECT order_id, customer_id, order_purchase_timestamp
FROM public.orders
WHERE order_status = 'delivered';

SELECT COUNT(*) FROM analytics.pedidos_entregues;
```

Com isso você pode ter `raw` (dados brutos), `staging` (limpos) e `analytics` (prontos pro painel). O `search_path` define em que schemas o Postgres procura uma tabela quando você não escreve o prefixo: `SHOW search_path;`.

## Tabelas temporárias e CREATE TABLE AS

```sql
-- cria uma tabela a partir de uma consulta (útil pra guardar um resultado intermediário)
CREATE TEMP TABLE receita_por_estado AS
SELECT c.customer_state, SUM(i.price) AS receita
FROM order_items i
JOIN orders o    ON o.order_id = i.order_id
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY c.customer_state;

SELECT * FROM receita_por_estado ORDER BY receita DESC LIMIT 3;
```

`TEMP` some ao fim da sessão. Sem `TEMP`, a tabela fica permanente, mas **não se atualiza** quando os dados de origem mudam (diferente de uma view).

# Alterando dados (DML)

DML (*Data Manipulation Language*): `INSERT`, `UPDATE`, `DELETE`. Como analista, você vai usar pra tabelas auxiliares e cargas. **Nunca altere as tabelas brutas do projeto:** limpe nas views.

## INSERT

```sql
CREATE TEMP TABLE metas (mes date PRIMARY KEY, meta numeric(12,2) NOT NULL);

-- uma linha
INSERT INTO metas (mes, meta) VALUES ('2018-01-01', 900000);

-- várias linhas
INSERT INTO metas (mes, meta) VALUES
    ('2018-02-01', 950000),
    ('2018-03-01', 1000000);

-- a partir de uma consulta
INSERT INTO metas (mes, meta)
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date,
       ROUND(SUM(i.price) * 1.10, 2)                -- meta = realizado + 10%
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_purchase_timestamp >= '2018-04-01'
  AND o.order_purchase_timestamp <  '2018-07-01'
GROUP BY 1;

SELECT * FROM metas ORDER BY mes;
```

Sempre escreva a **lista de colunas** no INSERT. Sem ela, o comando depende da ordem das colunas da tabela e quebra se alguém adicionar uma.

## RETURNING: ver o que foi inserido ou alterado

```sql
CREATE TEMP TABLE log_cargas (
    id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tabela    text NOT NULL,
    linhas    integer,
    carregado timestamptz DEFAULT now()
);

INSERT INTO log_cargas (tabela, linhas)
VALUES ('orders', 99441), ('order_items', 112650)
RETURNING id, tabela, carregado;
```

## UPDATE

```sql
CREATE TEMP TABLE produtos_teste AS
SELECT product_id, product_category_name FROM products LIMIT 1000;

UPDATE produtos_teste
SET product_category_name = 'sem_categoria'
WHERE product_category_name IS NULL
RETURNING product_id, product_category_name;
```

UPDATE usando dados de outra tabela (`FROM`):

```sql
CREATE TEMP TABLE produtos_en AS
SELECT product_id, product_category_name, NULL::text AS categoria_en
FROM products LIMIT 1000;

UPDATE produtos_en pe
SET categoria_en = t.product_category_name_english
FROM product_category_name_translation t
WHERE t.product_category_name = pe.product_category_name;

SELECT COUNT(*) AS total, COUNT(categoria_en) AS traduzidos FROM produtos_en;
```

> **UPDATE ou DELETE sem WHERE altera a tabela inteira.** Antes de rodar, troque o `UPDATE ... SET` por um `SELECT` com o mesmo `WHERE` e confira as linhas. Melhor ainda: rode dentro de uma transação (capítulo 13) e só dê `COMMIT` depois de conferir.

## DELETE

```sql
CREATE TEMP TABLE pedidos_teste AS
SELECT order_id, order_status FROM orders;

DELETE FROM pedidos_teste
WHERE order_status IN ('created', 'approved')
RETURNING order_id, order_status;
```

DELETE com base em outra tabela (`USING`):

```sql
CREATE TEMP TABLE pedidos_teste2 AS SELECT order_id FROM orders;

DELETE FROM pedidos_teste2 pt
USING order_items i
WHERE i.order_id = pt.order_id
  AND i.price > 3000;

SELECT COUNT(*) AS restantes FROM pedidos_teste2;
```

## UPSERT: INSERT ... ON CONFLICT

Insere, ou atualiza se a chave já existir. Útil pra cargas que podem rodar de novo.

```sql
CREATE TEMP TABLE metas_upsert (mes date PRIMARY KEY, meta numeric(12,2));
INSERT INTO metas_upsert VALUES ('2018-01-01', 900000);

INSERT INTO metas_upsert (mes, meta)
VALUES ('2018-01-01', 950000),       -- já existe: atualiza
       ('2018-02-01', 980000)        -- não existe: insere
ON CONFLICT (mes) DO UPDATE
SET meta = EXCLUDED.meta;            -- EXCLUDED = a linha que tentou entrar

SELECT * FROM metas_upsert ORDER BY mes;
```

`ON CONFLICT DO NOTHING` simplesmente ignora as linhas que já existem.

## COPY e \copy: carregar e exportar arquivos

`COPY` lê e grava arquivos **no servidor** do banco (exige permissão especial). `\copy` (do `psql`) faz o mesmo com arquivos **na sua máquina** e é o que você costuma usar.

```text
\copy orders FROM 'data/archive/olist_orders_dataset.csv' WITH (FORMAT csv, HEADER true)

\copy (SELECT customer_state, COUNT(*) FROM customers GROUP BY 1) TO 'clientes_por_estado.csv' WITH (FORMAT csv, HEADER true)
```

O segundo exporta o resultado de uma consulta pra CSV: ótimo pra mandar uma tabela pra alguém ou abrir no Excel.

`COPY` é muito mais rápido que vários `INSERT` (é o que ferramentas de carga usam por baixo).

# Views, materialized views e funções

## Views

Uma **view** é uma consulta salva com nome. Ela **não guarda dados**: cada vez que você consulta a view, a consulta por trás roda de novo, sempre com os dados atuais.

```sql
CREATE VIEW vw_pedidos AS
SELECT o.order_id,
       o.customer_id,
       c.customer_unique_id,
       c.customer_state,
       o.order_status,
       o.order_purchase_timestamp,
       DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes_compra,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       CASE WHEN o.order_delivered_customer_date IS NULL THEN NULL
            ELSE o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date
       END                                                    AS atrasado,
       o.order_delivered_customer_date::date
         - o.order_estimated_delivery_date::date             AS dias_de_atraso
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id;

SELECT mes_compra, COUNT(*) AS pedidos,
       ROUND(100.0 * COUNT(*) FILTER (WHERE atrasado) / COUNT(atrasado), 2) AS pct_atraso
FROM vw_pedidos
WHERE order_status = 'delivered'
  AND mes_compra >= '2018-01-01'
GROUP BY 1
ORDER BY 1;
```

**Por que views no seu projeto:**

- As regras de limpeza (o que é atraso, quais status contam) ficam **em um lugar só**.
- Power BI e Metabase leem a view, e os dois mostram os mesmos números.
- Se você mudar uma regra, muda a view, e todas as consultas e painéis mudam junto.

```sql
CREATE OR REPLACE VIEW vw_pedidos AS ...   -- recria (pode acrescentar colunas no fim)
DROP VIEW IF EXISTS vw_pedidos;            -- apaga
```

`CREATE OR REPLACE VIEW` não deixa remover nem renomear colunas existentes. Pra isso, `DROP VIEW` e crie de novo.

### Exemplo: as views tratadas do projeto

```sql
-- itens com receita, frete e categoria traduzida
CREATE VIEW vw_itens AS
SELECT i.order_id,
       i.order_item_id,
       i.product_id,
       i.seller_id,
       i.price,
       i.freight_value,
       COALESCE(t.product_category_name_english,
                p.product_category_name,
                'sem_categoria')                        AS categoria
FROM order_items i
JOIN products p ON p.product_id = i.product_id
LEFT JOIN product_category_name_translation t
       ON t.product_category_name = p.product_category_name;

-- uma avaliação por pedido (a mais recente)
CREATE VIEW vw_avaliacoes AS
SELECT DISTINCT ON (order_id)
       order_id, review_id, review_score, review_creation_date, review_answer_timestamp
FROM order_reviews
ORDER BY order_id, review_answer_timestamp DESC;

SELECT (SELECT COUNT(*) FROM vw_itens)      AS itens,
       (SELECT COUNT(*) FROM vw_avaliacoes) AS avaliacoes_unicas;
```

## Materialized views

Uma **materialized view** guarda o **resultado** da consulta em disco. Fica muito mais rápida de consultar, mas **não se atualiza sozinha**: você precisa dar `REFRESH`.

```sql
CREATE MATERIALIZED VIEW mv_receita_mensal AS
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes,
       COUNT(DISTINCT o.order_id)                            AS pedidos,
       SUM(i.price)                                          AS receita
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1;

CREATE UNIQUE INDEX ON mv_receita_mensal (mes);   -- permite REFRESH CONCURRENTLY

REFRESH MATERIALIZED VIEW mv_receita_mensal;

SELECT * FROM mv_receita_mensal ORDER BY mes DESC LIMIT 3;
```

| | View | Materialized view |
|---|---|---|
| Guarda dados? | não | sim |
| Sempre atualizada? | sim | só após `REFRESH` |
| Velocidade | a da consulta por trás | rápida (lê o resultado pronto) |
| Use quando | a consulta é leve ou os dados mudam muito | a consulta é pesada e os dados mudam pouco (painel diário) |

`REFRESH MATERIALIZED VIEW CONCURRENTLY nome;` atualiza sem bloquear quem está lendo, mas exige um índice único na materialized view.

## Funções

Funções guardam lógica reutilizável no banco. Analistas usam pouco, mas é bom saber ler e escrever uma simples.

### Função em SQL

```sql
CREATE FUNCTION fn_ticket_medio(uf char(2))
RETURNS numeric
LANGUAGE sql
STABLE                         -- não altera dados; mesmo resultado na mesma consulta
AS $$
    SELECT ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2)
    FROM orders o
    JOIN customers c   ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
      AND c.customer_state = uf;
$$;

SELECT fn_ticket_medio('SP') AS sp, fn_ticket_medio('RJ') AS rj, fn_ticket_medio('AC') AS ac;
```

`$$ ... $$` delimita o corpo da função (evita ter que escapar aspas simples dentro dele).

### Função que devolve uma tabela

```sql
CREATE FUNCTION fn_top_categorias(uf char(2), n integer)
RETURNS TABLE (categoria text, receita numeric)
LANGUAGE sql STABLE
AS $$
    SELECT p.product_category_name, SUM(i.price)
    FROM order_items i
    JOIN orders o    ON o.order_id = i.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN products p  ON p.product_id = i.product_id
    WHERE c.customer_state = uf
    GROUP BY 1
    ORDER BY 2 DESC
    LIMIT n;
$$;

SELECT * FROM fn_top_categorias('MG', 3);
```

### Função em PL/pgSQL (com lógica)

PL/pgSQL é a linguagem procedural do Postgres: tem variáveis, `IF`, laços.

```sql
CREATE FUNCTION fn_classifica_atraso(dias integer)
RETURNS text
LANGUAGE plpgsql IMMUTABLE
AS $$
BEGIN
    IF dias IS NULL THEN
        RETURN 'sem entrega';
    ELSIF dias <= 0 THEN
        RETURN 'no prazo';
    ELSIF dias <= 7 THEN
        RETURN 'até 1 semana';
    ELSE
        RETURN 'mais de 1 semana';
    END IF;
END;
$$;

SELECT fn_classifica_atraso(
           order_delivered_customer_date::date - order_estimated_delivery_date::date) AS faixa,
       COUNT(*) AS pedidos
FROM orders
GROUP BY 1
ORDER BY 2 DESC;
```

- `IMMUTABLE`: o resultado depende só dos argumentos (pode ser usada em índices).
- `STABLE`: lê o banco, mas não altera, e dá o mesmo resultado dentro de uma consulta.
- `VOLATILE` (padrão): pode mudar a cada chamada (ex.: usa `random()` ou altera dados).

### Procedures

Uma `PROCEDURE` é parecida com uma função, mas não devolve valor e pode controlar transações (`COMMIT` dentro dela). Serve pra rotinas de carga. Chama-se com `CALL`.

```sql
CREATE PROCEDURE sp_atualiza_paineis()
LANGUAGE plpgsql
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW mv_receita_mensal;
END;
$$;

CALL sp_atualiza_paineis();
```

> Regra prática pra analista: coloque a lógica de **negócio** em views (fáceis de ler e auditar). Funções e procedures ficam pra cálculos repetidos ou rotinas de manutenção.

# Índices e desempenho

## O que é um índice

Um índice é uma estrutura extra, ordenada, que permite achar linhas **sem ler a tabela inteira**, como o índice remissivo de um livro. Sem índice, o banco faz um **Seq Scan** (lê tudo). Com índice, pode ir direto às linhas.

O custo: o índice ocupa espaço e deixa `INSERT`, `UPDATE` e `DELETE` mais lentos (cada alteração atualiza também o índice). Por isso não se cria índice em tudo.

## Tipos de índice

| Tipo | Bom para |
|---|---|
| **B-tree** (padrão) | `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, `LIKE 'abc%'` |
| **Hash** | só `=` |
| **GIN** | JSONB, arrays, busca de texto completo, `LIKE '%abc%'` (com `pg_trgm`) |
| **GiST** | dados geográficos, intervalos |
| **BRIN** | tabelas enormes ordenadas naturalmente por uma coluna (ex.: data de inserção) |

No dia a dia, 95% dos índices são B-tree.

## Criando índices

```sql
CREATE INDEX idx_orders_compra ON orders (order_purchase_timestamp);

-- composto: a ORDEM das colunas importa
CREATE INDEX idx_orders_status_compra ON orders (order_status, order_purchase_timestamp);

-- parcial: só indexa parte das linhas (menor e mais rápido)
CREATE INDEX idx_orders_entregues ON orders (order_purchase_timestamp)
WHERE order_status = 'delivered';

-- de expressão: indexa o resultado de uma função
CREATE INDEX idx_customers_cidade_minuscula ON customers (LOWER(customer_city));

-- único: também garante que não haja repetição
CREATE UNIQUE INDEX idx_traducao_en ON product_category_name_translation (product_category_name_english);
```

```sql
-- em produção, para não bloquear a tabela enquanto cria (não roda dentro de transação)
CREATE INDEX CONCURRENTLY idx_nome ON tabela (coluna);

DROP INDEX IF EXISTS idx_nome;
```

**Índice composto `(a, b)`** serve pra filtros em `a`, ou em `a` e `b`. **Não serve** (ou serve mal) pra filtrar só por `b`. Pense na lista telefônica ordenada por sobrenome e depois nome: achar "Silva, Ana" é fácil, achar todas as "Ana" exige ler tudo.

## Quando criar um índice

**Crie** em colunas que aparecem muito em:

- `WHERE` com boa seletividade (o filtro devolve uma parte pequena da tabela);
- condições de `JOIN` (FKs: o Postgres **não** cria índice em FK automaticamente);
- `ORDER BY ... LIMIT` (top N).

**Não adianta** em:

- tabelas pequenas (ler tudo é mais rápido);
- colunas com poucos valores distintos quando o filtro pega muita coisa (ex.: `order_status = 'delivered'` pega 97% da tabela: um Seq Scan é melhor);
- colunas que você envolve numa função no `WHERE` (veja "sargável" abaixo).

## EXPLAIN: como o banco vai executar

`EXPLAIN` mostra o **plano** escolhido, sem executar. `EXPLAIN ANALYZE` **executa** a consulta e mostra os tempos reais.

```sql
EXPLAIN
SELECT order_id, order_status
FROM orders
WHERE customer_id = '3ce436f183e68e07877b285a838db11a';
```

```text
Index Scan using idx_orders_customer on orders  (cost=0.42..8.44 rows=1 width=42)
  Index Cond: ((customer_id)::text = '3ce436f183e68e07877b285a838db11a'::text)
```

Como ler:

- **Index Scan using idx_orders_customer:** usou o índice da FK `customer_id`, criado pelo `00_schema.sql`.
- **cost=inicial..total:** custo estimado, em unidades arbitrárias. Serve pra comparar planos, não é tempo.
- **rows:** quantas linhas o banco **estima** que vão sair desse passo.
- **width:** tamanho médio de cada linha, em bytes.

### Antes e depois de um índice

Sem índice na data da compra, filtrar por período obriga a ler a tabela toda:

```sql
EXPLAIN ANALYZE
SELECT COUNT(*)
FROM orders
WHERE order_purchase_timestamp >= '2018-08-01'
  AND order_purchase_timestamp <  '2018-08-08';
```

```text
Aggregate  (cost=3306.22..3306.23 rows=1 width=8) (actual time=3.673..3.674 rows=1.00 loops=1)
  Buffers: shared hit=1809
  ->  Seq Scan on orders  (cost=0.00..3300.61 rows=2242 width=0) (actual time=0.008..3.588 rows=2190.00 loops=1)
        Filter: ((order_purchase_timestamp >= '2018-08-01 00:00:00'::timestamp without time zone) AND (order_purchase_timestamp < '2018-08-08 00:00:00'::timestamp without time zone))
        Rows Removed by Filter: 97251
        Buffers: shared hit=1809
Planning:
  Buffers: shared hit=13
Planning Time: 0.073 ms
Execution Time: 3.726 ms
```

Criando o índice e repetindo a mesma consulta:

```sql
CREATE INDEX idx_orders_compra ON orders (order_purchase_timestamp);
ANALYZE orders;

EXPLAIN ANALYZE
SELECT COUNT(*)
FROM orders
WHERE order_purchase_timestamp >= '2018-08-01'
  AND order_purchase_timestamp <  '2018-08-08';
```

```text
Aggregate  (cost=77.41..77.42 rows=1 width=8) (actual time=0.195..0.196 rows=1.00 loops=1)
  Buffers: shared hit=1 read=8
  ->  Index Only Scan using idx_orders_compra on orders  (cost=0.29..71.95 rows=2183 width=0) (actual time=0.014..0.137 rows=2190.00 loops=1)
        Index Cond: ((order_purchase_timestamp >= '2018-08-01 00:00:00'::timestamp without time zone) AND (order_purchase_timestamp < '2018-08-08 00:00:00'::timestamp without time zone))
        Heap Fetches: 0
        Index Searches: 1
        Buffers: shared hit=1 read=8
Planning:
  Buffers: shared hit=6 read=1
Planning Time: 0.078 ms
Execution Time: 0.207 ms
```

Compare o **Execution Time** dos dois. É exatamente o que o arquivo `06_otimizacao_explain.sql` do projeto pede: anote a consulta, o plano antes, o índice criado, o plano depois e a diferença de tempo.

### Os nós mais comuns num plano

| Nó | O que significa |
|---|---|
| **Seq Scan** | lê a tabela inteira |
| **Index Scan** | usa o índice pra achar as linhas e depois busca cada uma na tabela |
| **Index Only Scan** | responde só com o índice, sem ir na tabela (o mais rápido) |
| **Bitmap Index Scan + Bitmap Heap Scan** | usa o índice pra marcar as páginas e depois lê só elas; comum quando o filtro pega uma quantidade média de linhas |
| **Nested Loop** | pra cada linha de um lado, procura no outro; ótimo quando um lado é pequeno |
| **Hash Join** | monta uma tabela hash de um lado e varre o outro; bom pra junções grandes sem índice |
| **Merge Join** | junta dois lados já ordenados |
| **Sort** | ordena (pode usar disco se não couber na memória: veja "external merge") |
| **HashAggregate / GroupAggregate** | o `GROUP BY` |
| **Gather / Parallel Seq Scan** | execução em paralelo, com vários processos |

O plano é uma **árvore**: leia de dentro pra fora (as linhas mais recuadas executam primeiro).

### O que procurar num plano lento

1. **Seq Scan numa tabela grande com filtro seletivo:** falta índice, ou a consulta impede o uso dele.
2. **Estimativa muito diferente da realidade** (`rows=10` estimado, `actual rows=500000`): estatísticas desatualizadas. Rode `ANALYZE tabela;`.
3. **Sort com "external merge Disk":** a ordenação não coube na memória.
4. **Nested Loop com muitas linhas dos dois lados:** costuma ser lento.

## Consultas sargáveis

Uma condição é **sargável** quando o banco consegue usar um índice pra ela. Envolver a coluna numa função ou conta **impede** o uso do índice comum.

```sql
CREATE INDEX idx_orders_compra ON orders (order_purchase_timestamp);
ANALYZE orders;

EXPLAIN
SELECT COUNT(*) FROM orders
WHERE DATE_TRUNC('month', order_purchase_timestamp) = '2018-08-01';
```

```text
Aggregate  (cost=3086.35..3086.36 rows=1 width=8)
  ->  Index Only Scan using idx_orders_compra on orders  (cost=0.29..3085.11 rows=497 width=0)
        Filter: (date_trunc('month'::text, order_purchase_timestamp) = '2018-08-01 00:00:00'::timestamp without time zone)
```

```sql
CREATE INDEX idx_orders_compra ON orders (order_purchase_timestamp);
ANALYZE orders;

EXPLAIN
SELECT COUNT(*) FROM orders
WHERE order_purchase_timestamp >= '2018-08-01'
  AND order_purchase_timestamp <  '2018-09-01';
```

```text
Aggregate  (cost=193.80..193.81 rows=1 width=8)
  ->  Index Only Scan using idx_orders_compra on orders  (cost=0.29..179.41 rows=5756 width=0)
        Index Cond: ((order_purchase_timestamp >= '2018-08-01 00:00:00'::timestamp without time zone) AND (order_purchase_timestamp < '2018-09-01 00:00:00'::timestamp without time zone))
```

Mesma pergunta, mesmo resultado, mas planos bem diferentes. Repare na linha abaixo do Index Only Scan:

- **Na primeira, `Filter`:** o banco não consegue usar o índice pra ir direto a agosto. Ele percorre o índice **inteiro** e testa o `DATE_TRUNC` em cada entrada (só usou o índice porque ele é menor que a tabela). Custo estimado: ~3086.
- **Na segunda, `Index Cond`:** o banco usa a ordenação do índice e vai direto ao trecho de agosto. Custo estimado: ~194, umas 16 vezes menos.

`Index Cond` é o sinal de que o índice está sendo usado pra **buscar**. `Filter` é o sinal de que as linhas estão sendo **testadas uma a uma**. Numa tabela maior, ou com um índice que não cobre a coluna, a forma não sargável vira um Seq Scan completo.

| Não sargável | Sargável (equivalente) |
|---|---|
| `WHERE DATE_TRUNC('month', d) = '2018-08-01'` | `WHERE d >= '2018-08-01' AND d < '2018-09-01'` |
| `WHERE EXTRACT(YEAR FROM d) = 2018` | `WHERE d >= '2018-01-01' AND d < '2019-01-01'` |
| `WHERE d::date = '2018-08-01'` | `WHERE d >= '2018-08-01' AND d < '2018-08-02'` |
| `WHERE price * 1.1 > 100` | `WHERE price > 100 / 1.1` |
| `WHERE LOWER(cidade) = 'recife'` | crie um índice de expressão em `LOWER(cidade)` |
| `WHERE nome LIKE '%silva'` | sem solução simples com B-tree (use `pg_trgm` + GIN) |

## Estatísticas, ANALYZE e VACUUM

O otimizador escolhe o plano com base em **estatísticas** sobre os dados (quantas linhas, valores mais comuns, distribuição). Elas são atualizadas automaticamente pelo **autovacuum**, mas depois de uma carga grande vale rodar na mão:

```sql
ANALYZE orders;
```

```sql
VACUUM orders;            -- recupera espaço de linhas apagadas/atualizadas
VACUUM ANALYZE orders;    -- os dois juntos
VACUUM FULL orders;       -- reescreve a tabela inteira (bloqueia; raramente necessário)
```

No Postgres, um `UPDATE` não sobrescreve a linha: cria uma versão nova e marca a antiga como morta. O `VACUUM` limpa essas versões mortas.

## Dicas gerais de desempenho

1. **Filtre cedo:** `WHERE` antes de `JOIN` e de `GROUP BY` sempre que possível.
2. **Traga só as colunas necessárias:** nada de `SELECT *` em consulta definitiva.
3. **Agregue antes de juntar** tabelas "muitos" (resolve o fan-out e reduz linhas).
4. **`EXISTS` em vez de `IN` com subconsultas grandes**, e `NOT EXISTS` em vez de `NOT IN`.
5. **`UNION ALL` em vez de `UNION`** quando não precisa remover duplicatas.
6. **Índices nas colunas de JOIN e de filtros frequentes**, e condições sargáveis.
7. **Materialized view** pra consultas pesadas que alimentam painéis.
8. **Meça antes e depois** com `EXPLAIN ANALYZE` e `\timing`. Não otimize no chute.

# Transações e concorrência

## O que é uma transação

Uma transação é um grupo de comandos que acontece **por inteiro ou não acontece**. Exemplo clássico: transferir dinheiro (debitar de uma conta e creditar em outra). Se faltar luz no meio, nenhuma das duas operações pode ficar pela metade.

```sql
BEGIN;                                   -- abre a transação

UPDATE contas SET saldo = saldo - 100 WHERE id = 1;
UPDATE contas SET saldo = saldo + 100 WHERE id = 2;

COMMIT;                                  -- confirma tudo
-- ou
ROLLBACK;                                -- desfaz tudo desde o BEGIN
```

No `psql`, cada comando fora de um `BEGIN` é uma transação sozinho (modo *autocommit*): ele é confirmado assim que termina.

## Use transações como rede de segurança

Antes de qualquer `UPDATE` ou `DELETE` importante:

```sql
BEGIN;

DELETE FROM tabela_auxiliar WHERE criado_em < '2018-01-01';
-- DELETE 1532

SELECT COUNT(*) FROM tabela_auxiliar;    -- confira o resultado

ROLLBACK;   -- se algo pareceu errado
-- COMMIT;  -- se estiver certo
```

## SAVEPOINT

Um ponto de retorno dentro da transação:

```sql
BEGIN;
INSERT INTO metas VALUES ('2018-01-01', 900000);
SAVEPOINT antes_do_update;
UPDATE metas SET meta = 0;               -- ops
ROLLBACK TO SAVEPOINT antes_do_update;   -- desfaz só o UPDATE
COMMIT;                                  -- o INSERT fica
```

## ACID

| Letra | Propriedade | Significa |
|---|---|---|
| **A** | Atomicidade | tudo ou nada |
| **C** | Consistência | as regras (constraints) sempre valem ao fim da transação |
| **I** | Isolamento | transações simultâneas não enxergam o trabalho pela metade umas das outras |
| **D** | Durabilidade | depois do `COMMIT`, o dado sobrevive a uma queda do servidor |

## Níveis de isolamento

Definem o que uma transação enxerga das outras que estão rodando ao mesmo tempo.

| Nível | O que evita | Observação |
|---|---|---|
| **Read Committed** (padrão do Postgres) | ler dados não confirmados | cada comando vê os dados confirmados até o seu início |
| **Repeatable Read** | o mesmo `SELECT` dar resultados diferentes dentro da transação | a transação inteira vê uma "foto" do início |
| **Serializable** | qualquer anomalia: o resultado é como se as transações rodassem uma após a outra | pode abortar transações com erro de serialização (a aplicação deve repetir) |

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
-- relatórios com várias consultas que precisam bater entre si
COMMIT;
```

Pra analista, o caso prático é: se você roda um relatório com várias consultas e precisa que elas vejam **exatamente os mesmos dados**, use `REPEATABLE READ`.

## Locks (bloqueios)

O Postgres usa **MVCC** (controle de concorrência por versões): **leituras não bloqueiam escritas e escritas não bloqueiam leituras**. Bloqueios acontecem principalmente entre duas escritas na mesma linha, ou com comandos de estrutura (`ALTER TABLE`, `DROP`, `TRUNCATE`, `CREATE INDEX` sem `CONCURRENTLY`).

Pra ver consultas rodando e quem está bloqueando:

```sql
SELECT pid, state, wait_event_type, LEFT(query, 60) AS consulta, now() - query_start AS rodando_ha
FROM pg_stat_activity
WHERE datname = current_database();
```

```sql
SELECT pg_cancel_backend(12345);     -- cancela a consulta do processo 12345
SELECT pg_terminate_backend(12345);  -- derruba a conexão inteira
```

**Deadlock:** duas transações esperando uma pela outra. O Postgres detecta e aborta uma delas com erro. Evita-se acessando as tabelas e linhas sempre na mesma ordem.


# Recursos extras do PostgreSQL

## JSONB

O Postgres guarda e consulta JSON. Aparece quando os dados vêm de APIs, eventos de aplicativo ou logs. Use `jsonb` (binário, indexável), não `json`.

| Operador | O que faz | Exemplo |
|---|---|---|
| `->` | pega um campo como JSON | `dados -> 'cliente'` |
| `->>` | pega um campo como texto | `dados ->> 'uf'` |
| `#>>` | pega um caminho como texto | `dados #>> '{cliente,uf}'` |
| `@>` | contém | `dados @> '{"uf": "SP"}'` |
| `?` | a chave existe | `dados ? 'cupom'` |

```sql
WITH eventos AS (
    SELECT jsonb_build_object(
               'pedido',  o.order_id,
               'status',  o.order_status,
               'cliente', jsonb_build_object('uf', c.customer_state, 'cidade', c.customer_city)
           ) AS dados
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    LIMIT 1000
)
SELECT dados ->> 'status'                AS status,
       dados #>> '{cliente,uf}'          AS uf,
       COUNT(*)                          AS eventos
FROM eventos
WHERE dados @> '{"status": "delivered"}'
GROUP BY 1, 2
ORDER BY eventos DESC
LIMIT 3;
```

```sql
-- o caminho inverso: montar JSON a partir de linhas (útil pra exportar)
SELECT jsonb_agg(jsonb_build_object('uf', customer_state, 'clientes', qtd) ORDER BY qtd DESC) AS top_estados
FROM (SELECT customer_state, COUNT(*) AS qtd FROM customers GROUP BY 1 ORDER BY 2 DESC LIMIT 3) t;
```

## Arrays

```sql
SELECT order_id,
       ARRAY_AGG(product_id ORDER BY order_item_id)          AS produtos,
       CARDINALITY(ARRAY_AGG(product_id))                    AS qtd,
       (ARRAY_AGG(price ORDER BY price DESC))[1]             AS item_mais_caro
FROM order_items
GROUP BY order_id
HAVING COUNT(*) >= 4
LIMIT 3;
```

```sql
-- ANY: compara com qualquer elemento do array
SELECT COUNT(*) AS pedidos_problematicos
FROM orders
WHERE order_status = ANY (ARRAY['canceled', 'unavailable']);
```

```sql
-- UNNEST: transforma um array em linhas
SELECT UNNEST(ARRAY['credit_card', 'boleto', 'voucher']) AS forma;
```

## Expressões regulares

| Operador | Significado |
|---|---|
| `~` | casa com o padrão (diferencia maiúsculas) |
| `~*` | casa, ignorando maiúsculas |
| `!~`, `!~*` | não casa |

```sql
SELECT DISTINCT customer_city
FROM customers
WHERE customer_city ~ '^sao '                 -- começa com "sao "
ORDER BY 1
LIMIT 5;
```

```sql
SELECT review_comment_message,
       REGEXP_REPLACE(review_comment_message, '[^a-zA-Z ]', '', 'g') AS so_letras
FROM order_reviews
WHERE review_comment_message ~* 'atras'       -- menciona atraso
LIMIT 3;
```

```sql
-- quantos comentários reclamam de atraso, por nota
SELECT review_score,
       COUNT(*) FILTER (WHERE review_comment_message ~* 'atras|demor|n[aã]o (chegou|recebi)') AS reclama_entrega,
       COUNT(review_comment_message) AS com_comentario
FROM order_reviews
GROUP BY review_score
ORDER BY review_score;
```

## Busca em texto (full text search)

Pra buscar palavras em textos longos, considerando variações (plural, acentos), o Postgres tem busca de texto completo:

```sql
SELECT COUNT(*) AS comentarios_sobre_entrega
FROM order_reviews
WHERE to_tsvector('portuguese', COALESCE(review_comment_message, ''))
      @@ to_tsquery('portuguese', 'entrega | prazo');
```

`to_tsvector` normaliza o texto (radical das palavras, sem palavras vazias como "de" e "o") e `to_tsquery` monta a busca. Pra tabelas grandes, crie um índice GIN sobre o `to_tsvector`.

## Valores aleatórios e amostras

```sql
-- amostra aleatória de 5 pedidos
SELECT order_id, order_status
FROM orders
ORDER BY RANDOM()
LIMIT 5;
```

```sql
-- amostra aproximada de 1% da tabela (muito mais rápido em tabelas grandes)
SELECT COUNT(*) AS linhas_na_amostra
FROM orders TABLESAMPLE SYSTEM (1);
```

## Informações sobre o banco

```sql
-- colunas de uma tabela (o padrão SQL; funciona em vários bancos)
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'orders'
ORDER BY ordinal_position;
```

```sql
-- tamanho das tabelas
SELECT relname                                    AS tabela,
       pg_size_pretty(pg_total_relation_size(oid)) AS tamanho_total
FROM pg_class
WHERE relkind = 'r' AND relnamespace = 'public'::regnamespace
ORDER BY pg_total_relation_size(oid) DESC;
```

```sql
SELECT version();
```

# Usuários e permissões

Num ambiente de empresa, você vai receber um usuário com acesso de **leitura** a alguns schemas. É bom entender como isso funciona.

```sql
-- criar um papel (role) que pode fazer login
CREATE ROLE analista LOGIN PASSWORD 'troque_esta_senha';

-- dar acesso de leitura
GRANT CONNECT ON DATABASE treino TO analista;
GRANT USAGE ON SCHEMA public TO analista;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analista;

-- tabelas criadas no futuro também ficam legíveis
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analista;

-- tirar uma permissão
REVOKE SELECT ON orders FROM analista;
```

| Comando | Serve para |
|---|---|
| `GRANT privilégio ON objeto TO papel` | dar permissão |
| `REVOKE privilégio ON objeto FROM papel` | tirar permissão |
| `\du` (no `psql`) | listar papéis |
| `\dp tabela` | ver as permissões de uma tabela |

Privilégios comuns: `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `REFERENCES`, `USAGE` (schemas), `CONNECT` (bancos), `EXECUTE` (funções).

**Boa prática:** painéis (Power BI, Metabase) devem se conectar com um usuário **só de leitura**. Assim, nenhum erro de configuração consegue apagar dados.

## Conectando por URL

Ferramentas e bibliotecas costumam pedir a conexão no formato:

```text
postgresql://usuario:senha@host:porta/banco
postgresql+psycopg2://usuario:senha@localhost:5432/treino     (SQLAlchemy)
```

Nunca coloque a senha no código que vai pro GitHub: use variável de ambiente ou um arquivo `.env` listado no `.gitignore`.

# Boas práticas e estilo

## Formatação

```sql
-- difícil de ler
select c.customer_state,count(distinct o.order_id) pedidos,sum(i.price) receita from orders o join customers c on c.customer_id=o.customer_id join order_items i on i.order_id=o.order_id where o.order_status='delivered' group by 1 order by 3 desc limit 5;
```

```sql
-- fácil de ler
SELECT   c.customer_state,
         COUNT(DISTINCT o.order_id) AS pedidos,
         SUM(i.price)               AS receita
FROM     orders o
JOIN     customers c   ON c.customer_id = o.customer_id
JOIN     order_items i ON i.order_id    = o.order_id
WHERE    o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY receita DESC
LIMIT    5;
```

Regras que deixam o SQL legível:

1. Palavras-chave em MAIÚSCULAS; nomes em minúsculas e `snake_case`.
2. Uma cláusula por linha; uma coluna por linha quando a lista for longa.
3. Alias curtos e consistentes (`o` pra orders, `i` pra items...), sempre com prefixo nas colunas quando há JOIN.
4. Alias descritivos pras colunas calculadas (`AS receita`, nunca `AS x`).
5. CTEs com nomes que dizem o que contêm (`receita_por_pedido`, não `t1`).
6. Vírgula no fim da linha (ou no começo, desde que consistente).

## Comente o porquê, não o quê

```sql
-- Receita mensal de pedidos entregues.
-- Decisões:
--   * receita = soma de price (sem frete), para comparar com o mercado;
--   * só 'delivered': os demais status ainda podem ser cancelados;
--   * agosto/2018 é o último mês completo do dataset.
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes,
       SUM(i.price)                                          AS receita
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp < '2018-09-01'
GROUP BY 1
ORDER BY 1;
```

`-- soma o preço` não ajuda ninguém. `-- sem frete, pra comparar com o mercado` ajuda.

## Como construir uma consulta difícil

1. **Escreva a pergunta em português** e defina cada termo ("cliente" = `customer_unique_id`; "venda" = pedido `delivered`).
2. **Ache a tabela de granularidade certa:** a pergunta é por pedido, por item, por cliente, por mês?
3. **Comece pequeno:** um `SELECT` da tabela principal com `LIMIT 10`.
4. **Acrescente um passo de cada vez** (um JOIN, um filtro, uma agregação) e confira o número de linhas a cada passo.
5. **Quebre em CTEs** quando passar de umas 15 linhas.
6. **Valide o resultado:** compare com um total conhecido, faça a conta de um caso na mão, confira se as partes somam o todo.

## Valide sempre

- O total por estado soma o total geral?
- O número de pedidos depois do JOIN é o mesmo de antes?
- O resultado é plausível? (Ticket médio de R$ 12 mil num e-commerce comum indica erro.)
- Os números batem entre SQL, Metabase e Power BI?

# Armadilhas comuns

| Armadilha | Sintoma | Como evitar |
|---|---|---|
| **Fan-out no JOIN** | soma inflada | agregue as tabelas "muitos" antes de juntar |
| **`NOT IN` com NULL** | resultado vazio sem motivo | use `NOT EXISTS` |
| **Divisão inteira** | taxa dá 0 | `100.0 * a / b` ou `a::numeric / b` |
| **Divisão por zero** | erro | `a / NULLIF(b, 0)` |
| **`ROUND` em double** | `function round(double precision, integer) does not exist` | `ROUND(x::numeric, 2)` |
| **`= NULL`** | nunca encontra nada | `IS NULL` |
| **LEFT JOIN + filtro da direita no WHERE** | vira INNER JOIN | filtro no `ON` |
| **`BETWEEN` com timestamp** | perde o último dia | `>= início AND < dia_seguinte_ao_fim` |
| **Comparar timestamp com data "00:00"** | atraso inflado (Olist!) | compare `::date` com `::date` |
| **`COUNT(*)` x `COUNT(col)` x `COUNT(DISTINCT col)`** | contagens diferentes do esperado | escolha conscientemente |
| **`customer_id` como pessoa** | recompra quase zero | `customer_unique_id` |
| **`DISTINCT` pra "consertar" duplicata** | esconde um JOIN errado | ache a causa |
| **Window function no WHERE** | erro | calcule numa CTE, filtre fora |
| **Filtro no mesmo SELECT do LAG** | primeiro mês sem anterior | LAG numa CTE, filtro fora |
| **`LAST_VALUE` com frame padrão** | devolve a própria linha | frame até `UNBOUNDED FOLLOWING` |
| **Média de médias** | média errada entre grupos de tamanhos diferentes | calcule sobre as linhas originais (média ponderada) |
| **`LIMIT` sem `ORDER BY`** | resultado muda entre execuções | sempre ordene |
| **`AND`/`OR` sem parênteses** | filtro errado | parênteses sempre |
| **Alias do SELECT no WHERE** | `column does not exist` | repita a expressão ou use CTE |
| **Aspas duplas em texto** | `column "delivered" does not exist` | texto usa aspas **simples** |
| **`TO_CHAR` antes de ordenar** | meses fora de ordem (ordem de texto) | ordene pela data, formate no fim |
| **Função na coluna do WHERE** | índice ignorado | condição sargável (intervalo) |
| **`NOW()` em dados históricos** | filtro não traz nada | use a data máxima do dataset |
| **`ORDER BY` dentro de view ou subconsulta** | ordem não garantida no resultado final | ordene na consulta final |

# Perguntas de entrevista

Perguntas que costumam aparecer em entrevistas e testes de analista de dados júnior, com o tipo de resposta esperado.

**1. Qual a diferença entre `WHERE` e `HAVING`?**
`WHERE` filtra linhas antes do agrupamento; `HAVING` filtra grupos depois. Por isso só o `HAVING` pode usar agregações como `SUM` ou `COUNT`. Quando o filtro não depende de agregação, prefiro `WHERE`, que é mais eficiente.

**2. Diferença entre `INNER JOIN` e `LEFT JOIN`?**
`INNER` mantém só as linhas que casam nos dois lados. `LEFT` mantém todas as linhas da tabela da esquerda e preenche com NULL as colunas da direita quando não há par. Uso `LEFT` quando não posso perder registros da tabela principal, ou pra achar quem não tem correspondência (`WHERE direita.id IS NULL`).

**3. `COUNT(*)`, `COUNT(coluna)` e `COUNT(DISTINCT coluna)`?**
`COUNT(*)` conta linhas; `COUNT(coluna)` conta valores não nulos; `COUNT(DISTINCT coluna)` conta valores distintos não nulos.

**4. `UNION` x `UNION ALL`?**
`UNION` remove duplicatas, o que exige um passo extra de ordenação ou hash. `UNION ALL` mantém tudo e é mais rápido. Uso `UNION ALL` sempre que sei que não há duplicatas ou quero mantê-las.

**5. `RANK`, `DENSE_RANK` e `ROW_NUMBER`?**
Com valores 10, 20, 20, 30: `ROW_NUMBER` dá 1, 2, 3, 4; `RANK` dá 1, 2, 2, 4 (pula); `DENSE_RANK` dá 1, 2, 2, 3 (não pula).

**6. O que é uma window function e como difere do `GROUP BY`?**
Uma window function calcula sobre um conjunto de linhas relacionadas sem colapsá-las: cada linha continua no resultado com o valor calculado ao lado. O `GROUP BY` reduz o grupo a uma linha só.

**7. Como pegar o top 3 por categoria?**
`ROW_NUMBER() OVER (PARTITION BY categoria ORDER BY valor DESC)` numa CTE, e depois `WHERE posicao <= 3`. Se empates precisarem ficar juntos, uso `DENSE_RANK`.

**8. Como remover duplicatas mantendo um registro?**
`ROW_NUMBER() OVER (PARTITION BY chave ORDER BY critério)` e manter `rn = 1`. No Postgres também dá pra usar `DISTINCT ON (chave) ... ORDER BY chave, critério`.

**9. O que é uma CTE e por que usar?**
É uma consulta nomeada com `WITH`, que funciona como uma tabela temporária dentro da consulta. Uso pra quebrar uma consulta longa em etapas legíveis e testáveis, e pra reutilizar um resultado intermediário.

**10. Subconsulta correlacionada: o que é e qual o problema?**
É uma subconsulta que referencia a consulta de fora e, logicamente, roda uma vez por linha. Pode ser lenta. Muitas vezes troco por um JOIN com uma agregação ou por uma window function.

**11. `EXISTS` x `IN`?**
Os dois fazem semi join. `EXISTS` para assim que acha um par e não tem o problema de NULL. Pro inverso, `NOT EXISTS` é seguro e `NOT IN` falha se a subconsulta tiver NULL.

**12. Como calcular crescimento mês a mês?**
Agrego por mês numa CTE, uso `LAG(receita) OVER (ORDER BY mes)` pra pegar o mês anterior e calculo `(atual - anterior) / anterior`. Filtro o período **depois** do `LAG`, senão o primeiro mês fica sem anterior.

**13. O que é fan-out e como evitar?**
É a multiplicação de linhas ao juntar uma tabela com duas tabelas "muitos" (ex.: itens e pagamentos do mesmo pedido). A soma fica inflada. Evito agregando cada tabela pela chave comum antes de juntar, e confiro a contagem de linhas depois de cada JOIN.

**14. Como você trata NULL?**
Primeiro entendo o que ele significa: dado faltante, "não se aplica" ou erro. Depois decido: excluir do cálculo, preencher com `COALESCE` ou manter, e documento. Lembro que agregações ignoram NULL e que `= NULL` nunca é verdadeiro.

**15. O que é um índice e quando criar?**
Uma estrutura ordenada que evita ler a tabela toda. Crio em colunas de JOIN e de filtros seletivos e frequentes. Não crio em tudo, porque índices ocupam espaço e deixam as escritas mais lentas.

**16. Como você investiga uma consulta lenta?**
Rodo `EXPLAIN ANALYZE` e procuro Seq Scans em tabelas grandes com filtro seletivo, estimativas de linhas muito erradas e ordenações em disco. Depois testo um índice, reescrevo condições não sargáveis, filtro mais cedo ou agrego antes de juntar, e comparo o tempo antes e depois.

**17. O que é uma view? E uma materialized view?**
A view é uma consulta salva: não guarda dados e sempre mostra o estado atual. A materialized view guarda o resultado, é rápida de ler, mas precisa de `REFRESH` pra atualizar. Uso view pra centralizar regras de negócio e materialized view pra consultas pesadas de painéis.

**18. Chave primária x chave estrangeira?**
A PK identifica unicamente cada linha (única e não nula). A FK referencia a PK de outra tabela e garante que a referência exista.

**19. O que é normalização?**
Organizar as tabelas pra evitar redundância: cada informação guardada em um lugar só (ex.: dados do cliente na tabela de clientes, não repetidos em cada pedido). Em análise e BI, às vezes desnormalizamos de propósito (modelo estrela) pra facilitar e acelerar as consultas.

**20. O que é ACID?**
Atomicidade (tudo ou nada), Consistência (as regras sempre valem), Isolamento (transações simultâneas não se atrapalham) e Durabilidade (o que foi confirmado não se perde).

**21. Como calcular a mediana no Postgres?**
`PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY coluna)`. Uso a mediana quando há valores extremos que distorcem a média, como preços.

**22. Como você calcularia a taxa de recompra?**
Defino "cliente" pela identidade real (`customer_unique_id` no Olist), pego a primeira compra de cada um e verifico se existe outra compra dentro da janela (ex.: 90 dias) com `LEAD` ou `EXISTS`. Excluo quem comprou pela primeira vez há menos de 90 dias do fim dos dados, porque ainda não teve tempo de voltar.

**23. Escreva uma consulta que encontre clientes que nunca compraram.**
`SELECT ... FROM clientes c WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)`, ou `LEFT JOIN ... WHERE p.id IS NULL`.

**24. Qual a ordem de execução de um SELECT?**
`FROM`/`JOIN`, `WHERE`, `GROUP BY`, `HAVING`, `SELECT` (incluindo window functions), `DISTINCT`, `ORDER BY`, `LIMIT`. Por isso não dá pra usar alias do `SELECT` no `WHERE`, mas dá no `ORDER BY`.

**25. Como garantir que seus números estão certos?**
Confiro contagens a cada JOIN, comparo com totais conhecidos, verifico se as partes somam o todo, testo casos na mão e comparo o resultado entre ferramentas. E documento as definições (o que é receita, o que é cliente), pra que outras pessoas cheguem no mesmo número.

# Exercícios

Resolva com o banco do projeto. O gabarito está no Apêndice C, mas tente sozinho antes: a parte valiosa é errar e descobrir por quê.

## Básico

1. Quantos pedidos existem em cada status? Ordene do maior pro menor.
2. Liste as 10 cidades com mais clientes (pessoas únicas), com o estado.
3. Qual o preço médio, mínimo e máximo dos itens? Arredonde a média em 2 casas.
4. Quantos produtos não têm categoria?
5. Quantos pedidos foram feitos em novembro de 2017? (Use um intervalo sargável.)
6. Quais formas de pagamento existem e quantos pagamentos de cada?

## Intermediário

7. Qual a receita (soma de `price`) por estado do cliente, só de pedidos entregues? Mostre os 5 maiores.
8. Qual o ticket médio por pedido entregue? (Cuidado com a granularidade.)
9. Quais vendedores venderam mais de 500 itens? Mostre o estado e a receita.
10. Qual a nota média por categoria de produto (em inglês quando houver), só categorias com pelo menos 500 avaliações?
11. Quantos pedidos não têm nenhum pagamento registrado?
12. Qual o dia da semana com mais pedidos?
13. Qual a taxa de cancelamento por mês em 2017?

## Avançado

14. Para cada estado, qual a categoria com maior receita?
15. Receita mensal de 2018 com a receita do mês anterior e a variação percentual.
16. Receita acumulada ao longo de 2017, mês a mês.
17. Quantas pessoas (`customer_unique_id`) compraram mais de uma vez? Que percentual isso representa?
18. Para cada pessoa que comprou mais de uma vez, quantos dias se passaram entre a primeira e a segunda compra? Qual a mediana?
19. Quais os 5 vendedores com maior percentual de entregas atrasadas, entre os que têm pelo menos 100 pedidos entregues?
20. Qual percentual da receita vem dos 10% de produtos que mais faturam?

# Apêndice A: cola rápida

## Estrutura de uma consulta

```sql
WITH etapa AS (SELECT ...)
SELECT   colunas, agregações, window functions
FROM     tabela t
JOIN     outra o ON o.chave = t.chave
WHERE    filtro de linhas
GROUP BY colunas não agregadas
HAVING   filtro de grupos
ORDER BY colunas
LIMIT    n;
```

## Funções que você vai usar toda semana

| Tarefa | Postgres |
|---|---|
| Primeiro dia do mês | `DATE_TRUNC('month', d)::date` |
| Ano, mês, dia da semana | `EXTRACT(YEAR FROM d)`, `EXTRACT(MONTH FROM d)`, `EXTRACT(DOW FROM d)` |
| Diferença em dias | `d2::date - d1::date` |
| Somar período | `d + INTERVAL '30 days'` |
| Formatar data | `TO_CHAR(d, 'DD/MM/YYYY')` |
| Texto pra data | `'2018-01-15'::date`, `TO_DATE('15/01/2018', 'DD/MM/YYYY')` |
| Converter tipo | `coluna::numeric`, `CAST(coluna AS integer)` |
| Se / senão | `CASE WHEN ... THEN ... ELSE ... END` |
| Trocar NULL | `COALESCE(col, valor)` |
| Evitar divisão por 0 | `a / NULLIF(b, 0)` |
| Percentual | `ROUND(100.0 * parte / total, 2)` |
| Contagem condicional | `COUNT(*) FILTER (WHERE condição)` |
| Mediana | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY col)` |
| Juntar textos | `STRING_AGG(col, ', ')` |
| Contém texto | `col ILIKE '%texto%'` |
| Número com zeros à esquerda | `LPAD(col::text, 5, '0')` |

## Window functions

| Tarefa | Postgres |
|---|---|
| Numerar dentro do grupo | `ROW_NUMBER() OVER (PARTITION BY g ORDER BY x DESC)` |
| Ranking com empate | `RANK()` / `DENSE_RANK()` |
| Valor anterior / seguinte | `LAG(x) OVER (ORDER BY d)` / `LEAD(x) OVER (ORDER BY d)` |
| Soma acumulada | `SUM(x) OVER (ORDER BY d ROWS UNBOUNDED PRECEDING)` |
| Média móvel de 3 | `AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)` |
| Total do grupo em cada linha | `SUM(x) OVER (PARTITION BY g)` |
| % do total | `x / SUM(x) OVER ()` |
| Quartis | `NTILE(4) OVER (ORDER BY x)` |

## Equivalências entre bancos

| Postgres | MySQL | SQL Server | BigQuery |
|---|---|---|---|
| `LIMIT 10` | `LIMIT 10` | `TOP 10` | `LIMIT 10` |
| `NOW()` | `NOW()` | `GETDATE()` | `CURRENT_TIMESTAMP()` |
| `DATE_TRUNC('month', d)` | `DATE_FORMAT(d, '%Y-%m-01')` | `DATETRUNC(month, d)` | `DATE_TRUNC(d, MONTH)` |
| `d2 - d1` (dias) | `DATEDIFF(d2, d1)` | `DATEDIFF(day, d1, d2)` | `DATE_DIFF(d2, d1, DAY)` |
| `ILIKE` | `LIKE` (já ignora maiúsculas por padrão) | `LIKE` (depende da collation) | `LOWER(x) LIKE` |
| `\|\|` | `CONCAT()` | `+` ou `CONCAT()` | `\|\|` ou `CONCAT()` |
| `x::integer` | `CAST(x AS SIGNED)` | `CAST(x AS INT)` | `CAST(x AS INT64)` |
| `COUNT(*) FILTER (WHERE ...)` | `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` | idem | `COUNTIF(...)` |
| `DISTINCT ON` | não tem (use `ROW_NUMBER`) | não tem | `QUALIFY ROW_NUMBER() ... = 1` |

# Apêndice B: comandos do psql

```text
CONEXÃO
psql -U usuario -d banco -h localhost -p 5432
psql ... -f arquivo.sql          executa um arquivo e sai
psql ... -c "SELECT 1;"          executa um comando e sai
\c banco                         troca de banco
\conninfo                        mostra a conexão atual

EXPLORAR
\l                               bancos
\dn                              schemas
\dt   \dt schema.*               tabelas
\d tabela                        colunas, índices, chaves
\d+ tabela                       idem, com tamanho e descrição
\dv  \dm  \di  \df  \du          views, materialized views, índices, funções, usuários

EXECUTAR E EDITAR
\i arquivo.sql                   executa um arquivo
\e                               abre o último comando no editor
\g                               repete o último comando
\r                               limpa o comando pendente
\watch 5                         repete o último comando a cada 5 segundos

SAÍDA
\x                               exibição vertical (liga/desliga)
\x auto                          vertical só quando a linha não couber
\pset pager off                  sem paginador
\timing                          mostra o tempo de cada comando
\o arquivo.txt                   manda a saída pra um arquivo (\o volta pra tela)
\copy (consulta) TO 'a.csv' WITH (FORMAT csv, HEADER true)

AJUDA
\?                               comandos do psql
\h SELECT                        sintaxe de um comando SQL
\q                               sai

PAGINADOR (quando aparecer ":" no fim da tela)
q  sai     espaço  próxima página     b  anterior     /texto  busca
```

Pra deixar configurações fixas, crie `~/.psqlrc`:

```text
\pset pager off
\timing on
\x auto
\set PROMPT1 '%n@%/%R%# '
```

# Apêndice C: gabarito dos exercícios

Existem várias respostas certas pra cada exercício. Se a sua for diferente e der o mesmo número, ótimo. Se der um número diferente, descubra qual das duas está errada e por quê.

**1. Pedidos por status**

```sql
SELECT order_status, COUNT(*) AS pedidos
FROM orders
GROUP BY order_status
ORDER BY pedidos DESC;
```

**2. Cidades com mais clientes**

```sql
SELECT customer_city, customer_state, COUNT(DISTINCT customer_unique_id) AS pessoas
FROM customers
GROUP BY customer_city, customer_state
ORDER BY pessoas DESC
LIMIT 10;
```

Agrupar também por estado evita juntar cidades homônimas de estados diferentes.

**3. Estatísticas de preço**

```sql
SELECT ROUND(AVG(price), 2) AS media, MIN(price) AS minimo, MAX(price) AS maximo
FROM order_items;
```

**4. Produtos sem categoria**

```sql
SELECT COUNT(*) AS sem_categoria
FROM products
WHERE product_category_name IS NULL;
```

**5. Pedidos em novembro de 2017**

```sql
SELECT COUNT(*) AS pedidos_nov_2017
FROM orders
WHERE order_purchase_timestamp >= '2017-11-01'
  AND order_purchase_timestamp <  '2017-12-01';
```

Novembro de 2017 tem a Black Friday: repare como o número se destaca dos meses vizinhos.

**6. Formas de pagamento**

```sql
SELECT payment_type, COUNT(*) AS pagamentos
FROM order_payments
GROUP BY payment_type
ORDER BY pagamentos DESC;
```

**7. Receita por estado**

```sql
SELECT c.customer_state, ROUND(SUM(i.price), 2) AS receita
FROM orders o
JOIN customers c   ON c.customer_id = o.customer_id
JOIN order_items i ON i.order_id    = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY receita DESC
LIMIT 5;
```

**8. Ticket médio**

```sql
WITH por_pedido AS (
    SELECT o.order_id, SUM(i.price) AS receita
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.order_id
)
SELECT ROUND(AVG(receita), 2) AS ticket_medio,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY receita))::numeric, 2) AS ticket_mediano
FROM por_pedido;
```

`AVG(i.price)` direto daria o **preço médio por item**, não por pedido. Agregar por pedido primeiro resolve a granularidade.

**9. Vendedores com mais de 500 itens**

```sql
SELECT s.seller_id, s.seller_state, COUNT(*) AS itens, ROUND(SUM(i.price), 2) AS receita
FROM order_items i
JOIN sellers s ON s.seller_id = i.seller_id
GROUP BY s.seller_id, s.seller_state
HAVING COUNT(*) > 500
ORDER BY itens DESC;
```

**10. Nota média por categoria**

```sql
WITH avaliacao AS (
    SELECT DISTINCT ON (order_id) order_id, review_score
    FROM order_reviews
    ORDER BY order_id, review_answer_timestamp DESC
),
categoria_do_pedido AS (
    SELECT DISTINCT i.order_id,
           COALESCE(t.product_category_name_english, p.product_category_name, 'sem_categoria') AS categoria
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    LEFT JOIN product_category_name_translation t ON t.product_category_name = p.product_category_name
)
SELECT cp.categoria, COUNT(*) AS avaliacoes, ROUND(AVG(a.review_score), 2) AS nota_media
FROM categoria_do_pedido cp
JOIN avaliacao a ON a.order_id = cp.order_id
GROUP BY cp.categoria
HAVING COUNT(*) >= 500
ORDER BY nota_media
LIMIT 10;
```

O `DISTINCT` em `categoria_do_pedido` evita contar a mesma avaliação várias vezes quando o pedido tem vários itens da mesma categoria.

**11. Pedidos sem pagamento**

```sql
SELECT COUNT(*) AS pedidos_sem_pagamento
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_payments pg WHERE pg.order_id = o.order_id);
```

**12. Dia da semana com mais pedidos**

```sql
SELECT EXTRACT(DOW FROM order_purchase_timestamp) AS dia_num,
       TO_CHAR(order_purchase_timestamp, 'TMDay')  AS dia,
       COUNT(*) AS pedidos
FROM orders
GROUP BY 1, 2
ORDER BY pedidos DESC;
```

**13. Taxa de cancelamento por mês em 2017**

```sql
SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS mes,
       COUNT(*) AS pedidos,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS taxa_cancelamento_pct
FROM orders
WHERE order_purchase_timestamp >= '2017-01-01'
  AND order_purchase_timestamp <  '2018-01-01'
GROUP BY 1
ORDER BY 1;
```

**14. Categoria campeã de cada estado**

```sql
WITH vendas AS (
    SELECT c.customer_state, p.product_category_name AS categoria, SUM(i.price) AS receita
    FROM order_items i
    JOIN orders o    ON o.order_id = i.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN products p  ON p.product_id = i.product_id
    WHERE o.order_status = 'delivered'
      AND p.product_category_name IS NOT NULL
    GROUP BY 1, 2
)
SELECT DISTINCT ON (customer_state) customer_state, categoria, ROUND(receita, 2) AS receita
FROM vendas
ORDER BY customer_state, receita DESC;
```

Versão portátil: `ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY receita DESC)` e filtrar `= 1`.

**15. Receita mensal de 2018 com variação**

```sql
WITH mensal AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes, SUM(i.price) AS receita
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
),
com_anterior AS (
    SELECT mes, receita, LAG(receita) OVER (ORDER BY mes) AS anterior
    FROM mensal
)
SELECT mes, ROUND(receita, 2) AS receita, ROUND(anterior, 2) AS mes_anterior,
       ROUND(100.0 * (receita - anterior) / anterior, 1) AS variacao_pct
FROM com_anterior
WHERE mes >= '2018-01-01' AND mes < '2018-09-01'
ORDER BY mes;
```

**16. Receita acumulada em 2017**

```sql
WITH mensal AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS mes, SUM(i.price) AS receita
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_purchase_timestamp >= '2017-01-01'
      AND o.order_purchase_timestamp <  '2018-01-01'
    GROUP BY 1
)
SELECT mes, ROUND(receita, 2) AS receita,
       ROUND(SUM(receita) OVER (ORDER BY mes ROWS UNBOUNDED PRECEDING), 2) AS acumulado
FROM mensal
ORDER BY mes;
```

Aqui filtrar 2017 **antes** é o certo: o acumulado deve começar em janeiro de 2017.

**17. Pessoas que compraram mais de uma vez**

```sql
WITH pedidos_por_pessoa AS (
    SELECT c.customer_unique_id, COUNT(*) AS pedidos
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT COUNT(*) FILTER (WHERE pedidos > 1) AS recompraram,
       COUNT(*)                            AS pessoas,
       ROUND(100.0 * COUNT(*) FILTER (WHERE pedidos > 1) / COUNT(*), 2) AS pct
FROM pedidos_por_pessoa;
```

**18. Dias até a segunda compra**

```sql
WITH compras AS (
    SELECT c.customer_unique_id,
           o.order_purchase_timestamp,
           ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp) AS n,
           LEAD(o.order_purchase_timestamp) OVER (PARTITION BY c.customer_unique_id
                                                  ORDER BY o.order_purchase_timestamp) AS proxima
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
)
SELECT COUNT(*) AS pessoas,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY proxima::date - order_purchase_timestamp::date) AS mediana_dias,
       ROUND(AVG(proxima::date - order_purchase_timestamp::date), 1)                             AS media_dias
FROM compras
WHERE n = 1
  AND proxima IS NOT NULL;
```

Dois achados aqui. Primeiro, a média fica bem acima da mediana: poucas pessoas que voltaram depois de muitos meses puxam a média pra cima, e por isso a mediana descreve melhor o cliente típico. Segundo, conte quantas segundas compras acontecem **no mesmo dia** da primeira (diferença 0): no Olist são cerca de 30% delas, provavelmente pedidos separados na mesma sessão. Isso pede uma decisão de definição, por exemplo "recompra = compra em outro dia", e vale documentar.

**19. Vendedores com mais atraso**

```sql
WITH entregas AS (
    SELECT DISTINCT i.seller_id, o.order_id,
           o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date AS atrasado
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT seller_id,
       COUNT(*)                                                 AS pedidos,
       ROUND(100.0 * COUNT(*) FILTER (WHERE atrasado) / COUNT(*), 1) AS pct_atraso
FROM entregas
GROUP BY seller_id
HAVING COUNT(*) >= 100
ORDER BY pct_atraso DESC
LIMIT 5;
```

O `DISTINCT` garante uma linha por vendedor e pedido, mesmo que o pedido tenha vários itens do mesmo vendedor.

**20. Receita dos 10% de produtos que mais faturam**

```sql
WITH receita AS (
    SELECT product_id, SUM(price) AS receita
    FROM order_items
    GROUP BY product_id
),
decis AS (
    SELECT receita, NTILE(10) OVER (ORDER BY receita DESC) AS decil
    FROM receita
)
SELECT ROUND(100.0 * SUM(receita) FILTER (WHERE decil = 1) / SUM(receita), 1) AS pct_receita_top10pct
FROM decis;
```
