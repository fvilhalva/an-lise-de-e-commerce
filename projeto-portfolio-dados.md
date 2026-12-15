# Projeto de portfólio: análise de e-commerce com SQL, Python, Metabase e Power BI

Projeto de treino pra praticar de uma vez o que as vagas de **analista de dados júnior** pedem:
manipulação de dados, SQL avançado (joins, subqueries, CTEs, window functions), Python, Power BI, Metabase, KPIs e comunicação.

**Ritmo:** sem prazo. É treino: vale mais fazer bem feito do que rápido.
**Resultado final:** um repositório no GitHub com README forte, queries organizadas, dois painéis (Metabase e Power BI) e um texto de conclusões.

> **Regra de ouro pra júnior:** recrutador se impressiona mais com **clareza** (pergunta → número → recomendação) do que com complexidade técnica. Os diferenciais da seção 9 só valem se o básico estiver redondo.

---

## 1. Objetivo e pergunta de negócio

Você é o analista de uma loja online e o gestor pergunta: **"Como está o desempenho do negócio, onde estamos perdendo dinheiro e o que devemos fazer?"**

Perguntas que o projeto vai responder:

1. Como a receita e o número de pedidos evoluem mês a mês?
2. Quais categorias e estados mais vendem?
3. Qual o ticket médio e como ele varia?
4. Qual a taxa de cancelamento e de atraso na entrega?
5. Atraso na entrega derruba a nota de avaliação?
6. Quantos clientes voltam a comprar (retenção)?

### Antes de começar: premissas

Pedido vago é normal no trabalho. Antes de abrir os dados, escreva em `docs/premissas.md`:

- 5 perguntas que você faria ao gestor (ex.: "receita inclui frete?", "pedido cancelado conta?", "qual período interessa?").
- O que você **assumiu** como resposta pra cada uma, já que não tem gestor de verdade.

---

## 2. Dataset

**Brazilian E-Commerce Public Dataset by Olist** (Kaggle).

Por que esse:
- É real (anonimizado) e em português do Brasil.
- É relacional, com várias tabelas (pedidos, clientes, itens, pagamentos, avaliações, produtos, vendedores). Isso força você a usar JOINs e CTEs de verdade.
- Tem sujeira normal de dado real (nulos, datas, categorias sem tradução), ótimo pra treinar limpeza.

### Armadilhas conhecidas (anote quando encontrar)

| Armadilha | O que acontece | Como evitar |
|---|---|---|
| Pedido tem vários itens **e** vários pagamentos | Juntar `orders` + `order_items` + `order_payments` multiplica linhas e **infla a receita** | Agregar cada tabela por `order_id` numa CTE antes de juntar |
| `customer_id` muda a cada pedido | Retenção/recompra dá quase zero | Usar `customer_unique_id` |
| Categoria em português sem tradução | Algumas categorias somem no join com a tabela de tradução | `LEFT JOIN` + tratar nulos |
| Pedidos sem data de entrega | Cálculo de atraso quebra ou distorce | Filtrar só `order_status = 'delivered'` com data preenchida, e documentar |
| Período com poucos dados no começo e no fim | Gráfico mensal mostra "queda" falsa | Cortar meses incompletos e explicar |
| Recompra é naturalmente baixa (~3%) | Parece bug | É um achado, não erro. Diga isso no texto |

Se cair numa dessas, ótimo: vira sua história de "erro real que cometi" na entrevista.

---

## 3. Stack

| Etapa | Ferramenta |
|---|---|
| Banco | PostgreSQL (no WSL) |
| Limpeza e carga | Python + pandas |
| Consultas | SQL (psql, DBeaver ou VS Code) |
| Painel 1 | Metabase (Docker) |
| Painel 2 | Power BI Desktop (Windows) |
| Versionamento | Git e GitHub |

**Teste a conectividade logo no começo**, não só na hora dos painéis:
- Power BI (Windows) → Postgres (WSL): normalmente `localhost` funciona no WSL2. Se não, use o IP do WSL (`hostname -I`) e libere o `listen_addresses` / `pg_hba.conf`.
- Metabase (Docker) → Postgres: tente `host.docker.internal` (Docker Desktop) ou `--network host` (Docker dentro do WSL).

---

## 4. Passo a passo

### Etapa 1: ambiente e dados

- [ ] Criar o repositório `analise-ecommerce` no GitHub, com `.gitignore` ignorando `data/*.csv`.
- [ ] Baixar o dataset do Kaggle (instruções em `data/README.md`, sem subir os CSVs).
- [ ] Criar o banco `ecommerce` no PostgreSQL.
- [ ] Carregar os CSVs (com `COPY` ou pandas `to_sql`) por um **script**, não na mão, pra ser reproduzível.
- [ ] Definir chaves primárias e estrangeiras nas tabelas.
- [ ] Desenhar o diagrama das tabelas e relações (dbdiagram.io ou DBeaver) e salvar em `docs/`.
- [ ] Escrever no README o que cada tabela representa e a **granularidade** dela (1 linha = 1 pedido? 1 item?).

### Etapa 2: qualidade e limpeza (Python + SQL)

- [ ] Verificar nulos, duplicados, tipos de coluna e datas inconsistentes (ex.: entrega antes da compra).
- [ ] Conferir as armadilhas da seção 2.
- [ ] Documentar **cada decisão** (ex.: "pedidos sem data de entrega foram excluídos do cálculo de atraso porque...").
- [ ] Criar views tratadas (ex.: `vw_pedidos`, `vw_itens`) que todas as consultas e painéis vão usar.
- [ ] Salvar em `docs/qualidade-dos-dados.md` o que encontrou, quantas linhas afetou e como resolveu.

> Esse arquivo vira sua história pra "como você lida com dado ruim".

### Etapa 3: definir os KPIs (antes do SQL)

Escrever a fórmula de cada um no README **antes** de calcular, pra não mudar a definição no meio do caminho.

| KPI | Fórmula (exemplo) | Pra que serve |
|---|---|---|
| Receita total e por mês | soma de `price` dos itens de pedidos entregues (decida se entra frete) | Saúde do negócio |
| Pedidos por mês | contagem distinta de `order_id` | Volume |
| Ticket médio | receita ÷ nº de pedidos | Valor por compra |
| Taxa de cancelamento | pedidos cancelados ÷ total de pedidos | Perda operacional |
| % de entregas atrasadas | entregues após a data estimada ÷ entregues | Qualidade logística |
| Nota média de avaliação | média de `review_score` | Satisfação |
| Receita por estado e categoria | receita agrupada | Onde focar |
| Taxa de recompra | clientes únicos com 2+ pedidos ÷ clientes únicos | Fidelização |

Escolher **3 ou 4** como principais do painel e explicar por que eles, e não os outros.

### Etapa 4: SQL avançado

Uma consulta por arquivo em `sql/`, cada uma começando com um comentário:

```sql
-- Pergunta: qual o crescimento da receita mês a mês?
-- Técnica: CTE + LAG
-- Resultado: (resumo do que achou)
```

Técnicas a usar de propósito:

- [ ] **JOINs** de 3 ou mais tabelas (pedidos, itens, produtos, clientes), sem duplicar linhas.
- [ ] **Agregações** com `GROUP BY` e `HAVING`.
- [ ] **CTEs** pra quebrar consultas grandes em etapas legíveis.
- [ ] **Subqueries** (ex.: clientes com gasto acima da média).
- [ ] **Window functions**: `ROW_NUMBER` (top N por grupo), `RANK`, `LAG` (crescimento mês a mês), soma acumulada.
- [ ] **CASE WHEN** pra criar faixas (ex.: atraso de 0, 1–7, 8+ dias) e comparar a nota em cada faixa.
- [ ] **Datas**: `DATE_TRUNC`, diferença entre datas, filtro de período.
- [ ] **Retenção/coorte**: tabela de coorte por mês da primeira compra e % que volta em até 90 dias.
- [ ] Uma consulta lenta analisada com `EXPLAIN ANALYZE`, melhorada com índice, com o antes/depois anotado.

### Etapa 5: painéis

**Metabase**
- [ ] Subir com Docker: `docker run -d -p 3000:3000 --name metabase metabase/metabase`
- [ ] Conectar no PostgreSQL (veja a dica de conectividade na seção 3).
- [ ] Criar perguntas salvas a partir das views tratadas e montar um painel com os KPIs principais.
- [ ] Adicionar pelo menos um filtro (período ou estado).

**Power BI**
- [ ] Conectar no mesmo banco (ou importar CSVs tratados).
- [ ] Montar um **modelo estrela** simples: fato de pedidos/itens + dimensões (cliente, produto, data).
- [ ] Criar uma **tabela calendário** e as medidas em **DAX** (receita, ticket médio, % atraso, variação mês a mês).
- [ ] Painel: KPIs no topo, receita por mês, receita por estado, atraso × nota, com segmentação por período.
- [ ] Conferir se os números do Power BI **batem** com o SQL e o Metabase. Se não baterem, investigar e anotar por quê.
- [ ] Exportar capturas de tela pra `docs/paineis/`.

### Etapa 6: conclusões e apresentação

- [ ] Escrever `docs/conclusoes.md` com **no máximo uma página**:
  - Os 3 principais achados, com números.
  - O que você recomenda fazer, em frases diretas ("com base nisso, sugiro X").
  - Limites da análise (o que os dados não mostram; correlação não é causa).
- [ ] Revisar o README e as capturas.
- [ ] Publicar o repositório.

---

## 5. Estrutura do repositório

```
analise-ecommerce/
├── README.md
├── .gitignore
├── data/
│   └── README.md        (como baixar o dataset; CSVs não vão pro Git)
├── scripts/
│   └── carga.py         (cria tabelas e carrega os CSVs)
├── sql/
│   ├── 00_views_tratadas.sql
│   ├── 01_vendas_por_mes.sql
│   ├── 02_ticket_medio.sql
│   ├── 03_cancelamento_e_atraso.sql
│   ├── 04_atraso_x_nota.sql
│   ├── 05_retencao_coorte.sql
│   ├── 06_otimizacao_explain.sql
│   └── ...
├── notebooks/           (exploração e limpeza em Python)
├── docs/
│   ├── diagrama-tabelas.png
│   ├── premissas.md
│   ├── qualidade-dos-dados.md
│   ├── conclusoes.md
│   └── paineis/         (capturas do Metabase e Power BI)
├── metabase/            (como subir e conectar)
└── powerbi/             (o .pbix, se não for grande)
```

**O README precisa ter, nessa ordem:**
1. A pergunta de negócio em uma frase.
2. Os principais achados em 3 a 5 linhas, com números.
3. Uma imagem do painel.
4. Stack e o que cada pasta contém.
5. Como reproduzir (passo a passo curto).
6. Decisões de limpeza e definições dos KPIs (ou link pros docs).

Recrutador geralmente lê só os itens 1 a 3. Capriche neles.

---

## 6. Treino de soft skills dentro do projeto

| Habilidade | Exercício |
|---|---|
| Explicar pra quem não é técnico | Explicar um achado em 3 frases, começando pela conclusão. Gravar em áudio e ouvir. |
| Raciocínio em voz alta | Resolver uma consulta falando o que pensa, sem silêncio. |
| Dado ruim e pedido vago | O `docs/premissas.md` da seção 1. |
| Autocrítica | Anotar um erro real que cometeu no projeto (ex.: join que duplicou linhas) e como percebeu. |
| Concluir com recomendação | Terminar cada análise com "com base nisso, sugiro X". |
| Contar história (STAR) | Transformar o projeto numa história curta: situação, tarefa, ação, resultado. |

---

## 7. Como falar do projeto numa entrevista

Roteiro de 2 minutos:

1. **Situação:** "Montei uma análise de um e-commerce real com cerca de 100 mil pedidos."
2. **Tarefa:** "Queria entender onde o negócio perdia dinheiro."
3. **Ação:** "Limpei os dados, escrevi consultas com CTEs e window functions, defini os KPIs e montei painéis no Metabase e no Power BI."
4. **Resultado:** "Descobri que [achado com número] e recomendei [ação]."
5. **Aprendizado:** "Um erro que cometi foi [X], e hoje eu [Y]."

Perguntas que podem vir:
- Por que escolheu esses KPIs e não outros?
- Como tratou os dados faltantes?
- Como garantiu que a receita não estava duplicada?
- Qual a diferença entre `customer_id` e `customer_unique_id` e por que importa?
- Atraso **causa** nota baixa ou só está associado? Como você saberia?
- O que você faria diferente com mais tempo?
- Como você explicaria isso pro gestor?

---

## 8. Checklist final

- [ ] `premissas.md` escrito antes de começar
- [ ] Banco carregado por script e documentado (com granularidade das tabelas)
- [ ] Limpeza registrada em `qualidade-dos-dados.md`
- [ ] Pelo menos 8 consultas SQL comentadas (com CTE, subquery, window function e coorte)
- [ ] `EXPLAIN ANALYZE` com antes/depois do índice
- [ ] 3 ou 4 KPIs com fórmula
- [ ] Painel no Metabase
- [ ] Painel no Power BI com DAX e tabela calendário
- [ ] Números conferidos entre SQL, Metabase e Power BI
- [ ] `conclusoes.md` com recomendação e limites
- [ ] README com achados e imagem do painel no topo
- [ ] Repositório público no GitHub
- [ ] História de 2 minutos ensaiada em voz alta
- [ ] Link do projeto no currículo e no LinkedIn

---

## 9. Diferenciais (pra quem já manja)

Opcionais. Escolha **um ou dois** e faça bem, em vez de todos pela metade.

- **Pipeline reproduzível:** um `docker-compose.yml` que sobe Postgres + Metabase, e um `make` (ou script) que carrega os dados e cria as views. Quem clonar roda tudo com 2 comandos.
- **Testes de qualidade em SQL:** consultas que devem retornar zero linhas (ex.: pedido com receita negativa, item sem pedido) rodando no script de carga.
- **Segmentação RFM:** classificar clientes por recência, frequência e valor, e sugerir uma ação pra cada segmento.
- **Atraso × nota com estatística simples:** comparar a nota média de entregas no prazo vs atrasadas com intervalo de confiança ou teste de hipótese em Python, e explicar o resultado em linguagem simples.
- **Análise geográfica:** mapa de receita e de % de atraso por estado, cruzando onde vende muito e entrega mal.
- **Frete:** peso do frete no valor do pedido por região, e se frete alto se relaciona com cancelamento ou nota baixa.
- **Comparar duas formas da mesma consulta** (subquery vs CTE vs window function) e medir com `EXPLAIN ANALYZE`.

> Fuja de coisas que não aparecem em vaga júnior de analista (machine learning pesado, Spark, Airflow). Elas tiram o foco da história principal.
