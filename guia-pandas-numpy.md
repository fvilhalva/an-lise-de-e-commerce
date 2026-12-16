# Guia de pandas e numpy para análise de dados (nível júnior)

Todos os exemplos usam o dataset Olist do projeto. Os CSVs ficam em `data/archive/`.

```python
import numpy as np
import pandas as pd

pedidos   = pd.read_csv("data/archive/olist_orders_dataset.csv")
itens     = pd.read_csv("data/archive/olist_order_items_dataset.csv")
clientes  = pd.read_csv("data/archive/olist_customers_dataset.csv")
reviews   = pd.read_csv("data/archive/olist_order_reviews_dataset.csv")
produtos  = pd.read_csv("data/archive/olist_products_dataset.csv")
```

> **Regra de ouro:** tudo que você faz em SQL, saiba fazer em pandas. Cada seção mostra o equivalente em SQL quando existir.

---

# PARTE 1: PANDAS

## 1. Carregar e salvar

| Função | O que faz |
|---|---|
| `read_csv` | lê um CSV |
| `to_csv` | salva em CSV |
| `read_sql` | lê o resultado de uma consulta SQL |
| `to_sql` | grava um DataFrame como tabela no banco |

```python
# ler
df = pd.read_csv("data/archive/olist_customers_dataset.csv")

# ler só algumas colunas e já converter datas
pedidos = pd.read_csv(
    "data/archive/olist_orders_dataset.csv",
    usecols=["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
    parse_dates=["order_purchase_timestamp"],
)

# salvar
df.to_csv("saida.csv", index=False)   # index=False evita uma coluna de índice extra

# banco de dados
from sqlalchemy import create_engine
engine = create_engine("postgresql+psycopg2://usuario:senha@localhost:5432/ecommerce")

clientes.to_sql("customers", engine, if_exists="replace", index=False)
resultado = pd.read_sql("SELECT order_status, COUNT(*) FROM orders GROUP BY 1", engine)
```

## 2. Inspecionar

| Função | O que mostra |
|---|---|
| `head(n)` / `tail(n)` | primeiras / últimas linhas |
| `shape` | (linhas, colunas) |
| `info()` | tipos e quantidade de não nulos |
| `describe()` | estatísticas das colunas numéricas |
| `dtypes` | tipo de cada coluna |
| `columns` | nomes das colunas |
| `value_counts()` | frequência de cada valor |
| `nunique()` | quantidade de valores distintos |
| `sample(n)` | linhas aleatórias |

```python
pedidos.head()                        # 5 primeiras linhas
pedidos.tail(3)                       # 3 últimas
pedidos.shape                         # (99441, 8)
pedidos.info()                        # tipos + nulos
pedidos.describe()                    # min, max, média, quartis
pedidos.dtypes                        # tipo de cada coluna
pedidos.columns.tolist()              # lista com os nomes

pedidos["order_status"].value_counts()                  # quantos pedidos por status
pedidos["order_status"].value_counts(normalize=True)    # em proporção (0 a 1)
clientes["customer_unique_id"].nunique()                # clientes únicos de verdade
pedidos.sample(5, random_state=42)                      # amostra reproduzível
```

SQL equivalente: `SELECT order_status, COUNT(*) FROM orders GROUP BY 1`.

## 3. Selecionar colunas e linhas

```python
# uma coluna (vira Series)
pedidos["order_status"]

# várias colunas (vira DataFrame): colchetes duplos
pedidos[["order_id", "order_status"]]

# loc: seleciona por RÓTULO (nome)
pedidos.loc[0:4, ["order_id", "order_status"]]     # linhas 0 a 4 (inclui o 4!)

# iloc: seleciona por POSIÇÃO
pedidos.iloc[0:5, 0:2]                              # linhas 0 a 4 (exclui o 5)
```

**Cuidado:** `loc` inclui o final do intervalo, `iloc` não.

## 4. Filtrar linhas

SQL equivalente: `WHERE`.

```python
# condição simples
entregues = pedidos[pedidos["order_status"] == "delivered"]

# várias condições: use & (e), | (ou), ~ (não), sempre com parênteses
sp_caros = itens[(itens["price"] > 100) & (itens["freight_value"] < 20)]

# isin: equivale ao IN
problemas = pedidos[pedidos["order_status"].isin(["canceled", "unavailable"])]

# ~ nega a condição (NOT)
ativos = pedidos[~pedidos["order_status"].isin(["canceled", "unavailable"])]

# between: equivale ao BETWEEN (inclui as pontas)
faixa = itens[itens["price"].between(50, 200)]

# query: escreve a condição como texto, mais legível
itens.query("price > 100 and freight_value < 20")

# texto: equivale ao LIKE
produtos[produtos["product_category_name"].str.contains("beleza", na=False)]
```

## 5. Valores nulos

SQL equivalente: `IS NULL`, `COALESCE`.

| Função | O que faz |
|---|---|
| `isna()` / `notna()` | marca nulos / não nulos |
| `dropna()` | remove linhas (ou colunas) com nulos |
| `fillna()` | preenche nulos |

```python
# quantos nulos por coluna (a primeira coisa a fazer em qualquer dado novo)
pedidos.isna().sum()

# % de nulos por coluna
(pedidos.isna().mean() * 100).round(2)

# linhas onde a data de entrega é nula
sem_entrega = pedidos[pedidos["order_delivered_customer_date"].isna()]

# remover linhas com nulo em colunas específicas
pedidos_ok = pedidos.dropna(subset=["order_delivered_customer_date"])

# preencher
produtos["product_category_name"] = produtos["product_category_name"].fillna("sem_categoria")
reviews["review_comment_message"] = reviews["review_comment_message"].fillna("")
```

**Decisão importante:** remover, preencher ou manter o nulo? Documente em `docs/qualidade-dos-dados.md`.

## 6. Duplicados

SQL equivalente: `SELECT DISTINCT`, `ROW_NUMBER() ... WHERE rn = 1`.

```python
# quantas linhas duplicadas (linha inteira igual)
clientes.duplicated().sum()

# duplicados pela chave que deveria ser única
pedidos.duplicated(subset=["order_id"]).sum()

# ver as linhas duplicadas
reviews[reviews.duplicated(subset=["order_id"], keep=False)].sort_values("order_id")

# remover, ficando com a primeira ocorrência
reviews_unicos = reviews.drop_duplicates(subset=["order_id"], keep="first")
```

No Olist, `order_reviews` tem pedidos com mais de uma avaliação. Se juntar sem tratar, a receita duplica.

## 7. Tipos, nomes e colunas

```python
# converter tipo
itens["price"] = itens["price"].astype(float)
clientes["customer_zip_code_prefix"] = clientes["customer_zip_code_prefix"].astype(str)

# renomear colunas
pedidos = pedidos.rename(columns={"order_purchase_timestamp": "data_compra"})

# remover colunas
pedidos = pedidos.drop(columns=["order_approved_at"])

# criar coluna nova
itens["valor_total"] = itens["price"] + itens["freight_value"]

# reordenar colunas
pedidos = pedidos[["order_id", "customer_id", "order_status"]]
```

## 8. Datas

SQL equivalente: `DATE_TRUNC`, `EXTRACT`, subtração de datas.

```python
# texto -> data (essencial; o CSV traz datas como string)
pedidos["order_purchase_timestamp"] = pd.to_datetime(pedidos["order_purchase_timestamp"])
pedidos["order_delivered_customer_date"] = pd.to_datetime(pedidos["order_delivered_customer_date"])
pedidos["order_estimated_delivery_date"] = pd.to_datetime(pedidos["order_estimated_delivery_date"])

# extrair partes (acessor .dt)
pedidos["ano"]        = pedidos["order_purchase_timestamp"].dt.year
pedidos["mes"]        = pedidos["order_purchase_timestamp"].dt.month
pedidos["dia_semana"] = pedidos["order_purchase_timestamp"].dt.day_name()

# truncar pro mês (equivale ao DATE_TRUNC('month', ...))
pedidos["ano_mes"] = pedidos["order_purchase_timestamp"].dt.to_period("M")

# diferença entre datas, em dias
pedidos["dias_entrega"] = (
    pedidos["order_delivered_customer_date"] - pedidos["order_purchase_timestamp"]
).dt.days

# atraso: entregue depois da data estimada
pedidos["atrasado"] = (
    pedidos["order_delivered_customer_date"] > pedidos["order_estimated_delivery_date"]
)

# filtrar por período
pedidos[pedidos["order_purchase_timestamp"] >= "2018-01-01"]
```

Se uma data não puder ser convertida: `pd.to_datetime(coluna, errors="coerce")` vira nulo em vez de dar erro.

## 9. Texto (`.str`)

```python
s = produtos["product_category_name"]

s.str.lower()                    # minúsculas
s.str.upper()                    # maiúsculas
s.str.strip()                    # tira espaços das pontas
s.str.replace("_", " ")          # troca trechos
s.str.contains("casa", na=False) # contém? (na=False trata nulos)
s.str.startswith("beleza")       # começa com?
s.str.len()                      # tamanho
s.str.split("_").str[0]          # divide e pega o primeiro pedaço
s.str.title()                    # Primeira Letra Maiúscula
```

## 10. Transformar valores

SQL equivalente: `CASE WHEN`.

```python
# map: troca valores usando um dicionário
mapa = {"delivered": "Entregue", "canceled": "Cancelado"}
pedidos["status_pt"] = pedidos["order_status"].map(mapa)

# replace: troca valores específicos
pedidos["order_status"] = pedidos["order_status"].replace({"unavailable": "canceled"})

# np.where: um CASE WHEN simples (se/senão)
pedidos["entrega"] = np.where(pedidos["atrasado"], "Atrasada", "No prazo")

# np.select: CASE WHEN com várias condições
condicoes = [
    pedidos["dias_atraso"] <= 0,
    pedidos["dias_atraso"].between(1, 7),
    pedidos["dias_atraso"] > 7,
]
rotulos = ["No prazo", "1 a 7 dias", "8+ dias"]
pedidos["faixa_atraso"] = np.select(condicoes, rotulos, default="Sem dado")

# pd.cut: divide número em faixas
itens["faixa_preco"] = pd.cut(
    itens["price"],
    bins=[0, 50, 150, 500, np.inf],
    labels=["barato", "médio", "caro", "premium"],
)

# apply: aplica uma função (mais lento; só use se não houver alternativa vetorizada)
produtos["nome_curto"] = produtos["product_category_name"].apply(
    lambda x: x[:10] if isinstance(x, str) else x
)
```

Prefira `np.where`, `np.select` e `.str` ao `apply`: são bem mais rápidos em tabelas grandes.

## 11. Agregar com `groupby`

SQL equivalente: `GROUP BY`. **É a função mais importante do pandas.**

```python
# contar linhas por grupo (COUNT)
pedidos.groupby("order_status").size()

# uma métrica
itens.groupby("order_id")["price"].sum()

# várias métricas de uma vez (agg)
resumo = itens.groupby("product_id").agg(
    receita=("price", "sum"),
    vendas=("order_id", "count"),
    preco_medio=("price", "mean"),
)

# agrupar por mais de uma coluna
pedidos.groupby(["ano", "mes"]).size()

# transformar o resultado em DataFrame normal
mensal = pedidos.groupby("ano_mes").size().reset_index(name="pedidos")

# COUNT(DISTINCT ...)
pedidos.groupby("ano_mes")["customer_id"].nunique()

# HAVING: filtre depois de agregar
vendas = itens.groupby("product_id")["price"].sum()
vendas[vendas > 10000]

# ordenar o resultado
resumo.sort_values("receita", ascending=False).head(10)
```

## 12. Tabelas dinâmicas

```python
# pivot_table: linhas x colunas, com uma métrica
pedidos.pivot_table(
    index="ano",
    columns="order_status",
    values="order_id",
    aggfunc="count",
    fill_value=0,
)

# crosstab: contagem cruzada, mais direto
pd.crosstab(pedidos["ano"], pedidos["order_status"])

# em proporção por linha
pd.crosstab(pedidos["ano"], pedidos["order_status"], normalize="index")
```

## 13. Juntar tabelas

SQL equivalente: `JOIN` e `UNION`.

```python
# INNER JOIN
base = pedidos.merge(itens, on="order_id", how="inner")

# LEFT JOIN
base = pedidos.merge(clientes, on="customer_id", how="left")

# colunas com nomes diferentes nas duas tabelas
base = itens.merge(
    produtos, left_on="product_id", right_on="product_id", how="left"
)

# indicator mostra de onde veio cada linha (ótimo pra debugar)
teste = pedidos.merge(itens, on="order_id", how="left", indicator=True)
teste["_merge"].value_counts()

# validate: dá erro se o JOIN não tiver a relação que você espera
pedidos.merge(clientes, on="customer_id", how="left", validate="many_to_one")

# concat: empilhar tabelas com as mesmas colunas (UNION ALL)
todos = pd.concat([df_2017, df_2018], ignore_index=True)
```

### A armadilha do JOIN que duplica receita

```python
print(len(pedidos), len(pedidos.merge(itens, on="order_id")))   # as linhas aumentaram!

# solução: agregar ANTES de juntar
itens_por_pedido = itens.groupby("order_id").agg(
    receita=("price", "sum"),
    frete=("freight_value", "sum"),
    qtd_itens=("order_item_id", "count"),
).reset_index()

base = pedidos.merge(itens_por_pedido, on="order_id", how="left")
print(len(pedidos), len(base))   # mesmo número: não duplicou
```

**Hábito:** confira o `shape` antes e depois de todo `merge`.

## 14. Ordenar e ranquear

SQL equivalente: `ORDER BY`, `LIMIT`, `RANK`.

```python
# ORDER BY
itens.sort_values("price", ascending=False)

# várias colunas
itens.sort_values(["order_id", "price"], ascending=[True, False])

# top N
itens.nlargest(10, "price")
itens.nsmallest(10, "price")

# RANK
itens["ranking_preco"] = itens["price"].rank(ascending=False, method="dense")

# top N por grupo (ROW_NUMBER ... PARTITION BY)
top3 = (
    itens.sort_values("price", ascending=False)
         .groupby("product_id")
         .head(3)
)
```

## 15. Funções de janela

SQL equivalente: `LAG`, `LEAD`, `SUM() OVER`, `AVG() OVER`.

```python
mensal = pedidos.groupby("ano_mes").size().reset_index(name="pedidos")

# LAG: valor do mês anterior
mensal["mes_anterior"] = mensal["pedidos"].shift(1)

# crescimento mês a mês
mensal["crescimento_pct"] = mensal["pedidos"].pct_change() * 100

# LEAD: valor do próximo mês
mensal["proximo_mes"] = mensal["pedidos"].shift(-1)

# soma acumulada
mensal["acumulado"] = mensal["pedidos"].cumsum()

# média móvel de 3 meses
mensal["media_movel_3m"] = mensal["pedidos"].rolling(window=3).mean()

# window por grupo (equivale ao PARTITION BY)
itens["receita_do_pedido"] = itens.groupby("order_id")["price"].transform("sum")
itens["pct_do_pedido"] = itens["price"] / itens["receita_do_pedido"]
```

`transform` devolve o resultado do `groupby` **na mesma quantidade de linhas** da tabela original, como `SUM() OVER (PARTITION BY ...)`.

## 16. Métricas rápidas

```python
itens["price"].sum()       # soma
itens["price"].mean()      # média
itens["price"].median()    # mediana (melhor que média quando há outliers)
itens["price"].min()
itens["price"].max()
itens["price"].std()       # desvio padrão
itens["price"].quantile(0.9)    # percentil 90
itens["price"].count()     # quantidade de não nulos

# taxa: média de uma coluna booleana = proporção de True
pedidos["atrasado"].mean() * 100     # % de entregas atrasadas
(pedidos["order_status"] == "canceled").mean() * 100   # taxa de cancelamento
```

## 17. Gráficos rápidos

```python
import matplotlib.pyplot as plt

# linha
mensal.plot(x="ano_mes", y="pedidos", kind="line", title="Pedidos por mês")

# barras
pedidos["order_status"].value_counts().plot(kind="bar")

# histograma
itens["price"].plot(kind="hist", bins=50)

# boxplot
itens.boxplot(column="price")

plt.tight_layout()
plt.show()
```

---

# PARTE 2: NUMPY

No dia a dia de análise você usa o numpy como **apoio** ao pandas. Não precisa estudar álgebra de arrays.

```python
import numpy as np
```

## 1. Valores especiais

```python
np.nan        # nulo numérico
np.inf        # infinito (útil como limite em pd.cut)

np.isnan(np.nan)      # True
np.isnan(5.0)         # False
```

## 2. Arrays básicos

```python
a = np.array([10, 20, 30, 40])

a.shape       # (4,)
a.dtype       # int64
a * 2         # [20 40 60 80]   operação em todos os elementos
a + a         # [20 40 60 80]
a[a > 15]     # [20 30 40]      filtro

np.arange(0, 10, 2)       # [0 2 4 6 8]
np.linspace(0, 1, 5)      # [0.   0.25 0.5  0.75 1.  ]
np.zeros(3)               # [0. 0. 0.]
np.ones(3)                # [1. 1. 1.]
```

Um `df["coluna"]` do pandas é, por baixo, um array numpy. Por isso essas operações funcionam igual nele.

## 3. Condições (o `CASE WHEN`)

```python
# np.where(condição, se_verdadeiro, se_falso)
np.where(a > 25, "alto", "baixo")        # ['baixo' 'baixo' 'alto' 'alto']

# np.select: várias condições
condicoes = [a < 15, a < 35]
valores   = ["baixo", "médio"]
np.select(condicoes, valores, default="alto")    # ['baixo' 'médio' 'médio' 'alto']
```

## 4. Estatísticas

```python
a = np.array([10, 20, 30, 40, 1000])

np.mean(a)              # 220.0   (média puxada pelo outlier)
np.median(a)            # 30.0    (mediana não é afetada)
np.std(a)               # desvio padrão
np.var(a)               # variância
np.min(a), np.max(a)
np.sum(a)
np.percentile(a, 90)    # percentil 90
np.corrcoef(x, y)       # matriz de correlação entre dois arrays
```

Exemplo de correlação com o Olist (atraso x nota):

```python
base = pedidos.merge(reviews, on="order_id").dropna(subset=["dias_atraso", "review_score"])
np.corrcoef(base["dias_atraso"], base["review_score"])[0, 1]
# valor entre -1 e 1; negativo = mais atraso, nota menor
```

## 5. Matemática

```python
np.round(3.14159, 2)     # 3.14
np.floor(3.9)            # 3.0   arredonda pra baixo
np.ceil(3.1)             # 4.0   arredonda pra cima
np.abs(-5)               # 5
np.sqrt(16)              # 4.0
np.log(100)              # logaritmo natural
np.log1p(100)            # log(1 + x), seguro quando x pode ser 0
np.exp(2)                # e elevado a 2
```

`np.log1p` é muito usado em preços e receitas, que têm distribuição muito assimétrica.

## 6. Tratar divisão por zero

```python
# evita erro/infinito ao calcular taxas
receita = np.array([100, 200, 0])
pedidos_qtd = np.array([10, 0, 5])

ticket = np.divide(receita, pedidos_qtd, out=np.zeros_like(receita, dtype=float), where=pedidos_qtd != 0)
# [10.  0.  0.]
```

No pandas, uma alternativa simples:

```python
df["ticket"] = (df["receita"] / df["pedidos"]).replace([np.inf, -np.inf], np.nan)
```

## 7. Funções que ignoram nulos

```python
b = np.array([1, 2, np.nan, 4])

np.mean(b)         # nan
np.nanmean(b)      # 2.333...   ignora o nan
np.nansum(b)       # 7.0
np.nanmax(b)       # 4.0
```

(No pandas, `mean()`, `sum()` etc. já ignoram nulos por padrão.)

---

# PARTE 3: COLA RÁPIDA SQL x PANDAS

| SQL | Pandas |
|---|---|
| `SELECT a, b` | `df[["a", "b"]]` |
| `WHERE x > 10` | `df[df["x"] > 10]` |
| `WHERE x IN (...)` | `df[df["x"].isin([...])]` |
| `WHERE x IS NULL` | `df[df["x"].isna()]` |
| `ORDER BY x DESC` | `df.sort_values("x", ascending=False)` |
| `LIMIT 10` | `.head(10)` |
| `DISTINCT` | `.drop_duplicates()` / `.unique()` |
| `COUNT(*)` | `.size()` / `len(df)` |
| `COUNT(DISTINCT x)` | `df["x"].nunique()` |
| `GROUP BY a` + `SUM(b)` | `df.groupby("a")["b"].sum()` |
| `HAVING` | filtrar o resultado do `groupby` |
| `JOIN` | `df1.merge(df2, on=..., how=...)` |
| `UNION ALL` | `pd.concat([...])` |
| `CASE WHEN` | `np.where` / `np.select` |
| `COALESCE(x, 0)` | `df["x"].fillna(0)` |
| `DATE_TRUNC('month', d)` | `df["d"].dt.to_period("M")` |
| `LAG(x)` | `df["x"].shift(1)` |
| `SUM(x) OVER (ORDER BY d)` | `df["x"].cumsum()` |
| `SUM(x) OVER (PARTITION BY a)` | `df.groupby("a")["x"].transform("sum")` |
| `RANK() OVER (...)` | `df["x"].rank()` |
| `ROW_NUMBER() ... = 1` | `groupby(...).head(1)` / `drop_duplicates` |

---

# PARTE 4: PRATICANDO COM O PROJETO

Exercícios curtos pra fixar. Resolva em pandas **e** em SQL e compare os resultados.

1. Quantos pedidos existem por status?
2. Qual % de pedidos tem data de entrega nula? Em quais status isso acontece?
3. Qual a receita por mês (só pedidos entregues)?
4. Qual o crescimento percentual mês a mês da receita?
5. Quais os 10 produtos com maior receita?
6. Qual o ticket médio por estado do cliente?
7. Qual a % de entregas atrasadas?
8. A nota média de pedidos atrasados é menor que a dos no prazo?
9. Quantos clientes (`customer_unique_id`) fizeram mais de um pedido?
10. Faça um `merge` de `pedidos` com `itens` e mostre que a quantidade de linhas aumentou. Depois corrija agregando antes.

Se os números do pandas e do SQL baterem, sua limpeza e seus JOINs estão certos.
