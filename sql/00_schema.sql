-- Esquema do banco `ecommerce` (dataset Olist): tabelas, chaves primárias e estrangeiras.
-- As chaves foram conferidas nos CSVs: 0 órfãos nas FKs abaixo e PKs únicas.
--
-- Como usar: rode ANTES da carga e carregue com COPY ou pandas to_sql(if_exists="append").
-- Ordem de carga (pais antes dos filhos):
--   customers, geolocation, sellers, products, product_category_name_translation,
--   orders, order_items, order_payments, order_reviews
--
--   psql -d ecommerce -f sql/00_schema.sql

DROP TABLE IF EXISTS order_reviews, order_payments, order_items, orders,
                     products, sellers, customers, geolocation,
                     product_category_name_translation CASCADE;

-- Clientes: customer_id é único por PEDIDO. A pessoa real é customer_unique_id.
CREATE TABLE customers (
    customer_id              VARCHAR(32) PRIMARY KEY,
    customer_unique_id       VARCHAR(32) NOT NULL,
    customer_zip_code_prefix INTEGER,
    customer_city            VARCHAR(100),
    customer_state           CHAR(2)
);

-- Geolocalização: o CEP se repete (e há ~262 mil linhas totalmente duplicadas).
-- Sem PK. Dica: ao carregar, remova duplicatas (drop_duplicates) ou agregue por CEP.
CREATE TABLE geolocation (
    geolocation_zip_code_prefix INTEGER,
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            VARCHAR(100),
    geolocation_state           CHAR(2)
);

CREATE TABLE sellers (
    seller_id              VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix INTEGER,
    seller_city            VARCHAR(100),
    seller_state           CHAR(2)
);

CREATE TABLE product_category_name_translation (
    product_category_name         VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100) NOT NULL
);

-- Os nomes "lenght" (com o erro de digitação) vêm assim no CSV original.
CREATE TABLE products (
    product_id                 VARCHAR(32) PRIMARY KEY,
    product_category_name      VARCHAR(100),
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER
    -- FK products -> translation NÃO criada: 13 produtos têm categoria sem tradução
    -- ('pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos').
    -- Para ativar, insira essas 2 categorias na tabela de tradução e rode:
    --   ALTER TABLE products ADD FOREIGN KEY (product_category_name)
    --       REFERENCES product_category_name_translation (product_category_name);
);

CREATE TABLE orders (
    order_id                      VARCHAR(32) PRIMARY KEY,
    customer_id                   VARCHAR(32) NOT NULL REFERENCES customers (customer_id),
    order_status                  VARCHAR(20) NOT NULL,
    order_purchase_timestamp      TIMESTAMP   NOT NULL,
    order_approved_at             TIMESTAMP,
    order_delivered_carrier_date  TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP   NOT NULL
);

-- 1 pedido tem N itens. 775 pedidos não têm nenhum item.
CREATE TABLE order_items (
    order_id            VARCHAR(32)   NOT NULL REFERENCES orders (order_id),
    order_item_id       INTEGER       NOT NULL,
    product_id          VARCHAR(32)   NOT NULL REFERENCES products (product_id),
    seller_id           VARCHAR(32)   NOT NULL REFERENCES sellers (seller_id),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10,2) NOT NULL,
    freight_value       NUMERIC(10,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

-- 1 pedido tem N pagamentos (até 29, ex.: cartão + voucher).
CREATE TABLE order_payments (
    order_id             VARCHAR(32)   NOT NULL REFERENCES orders (order_id),
    payment_sequential   INTEGER       NOT NULL,
    payment_type         VARCHAR(20),
    payment_installments INTEGER,
    payment_value        NUMERIC(10,2),
    PRIMARY KEY (order_id, payment_sequential)
);

-- review_id repete entre pedidos, então a PK é composta.
CREATE TABLE order_reviews (
    review_id               VARCHAR(32) NOT NULL,
    order_id                VARCHAR(32) NOT NULL REFERENCES orders (order_id),
    review_score            SMALLINT    CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    PRIMARY KEY (review_id, order_id)
);

-- Índices nas FKs (o Postgres não cria automaticamente) pra acelerar os JOINs.
CREATE INDEX idx_orders_customer     ON orders (customer_id);
CREATE INDEX idx_items_product       ON order_items (product_id);
CREATE INDEX idx_items_seller        ON order_items (seller_id);
CREATE INDEX idx_reviews_order       ON order_reviews (order_id);
CREATE INDEX idx_customers_unique    ON customers (customer_unique_id);
CREATE INDEX idx_customers_zip       ON customers (customer_zip_code_prefix);
CREATE INDEX idx_sellers_zip         ON sellers (seller_zip_code_prefix);
CREATE INDEX idx_geolocation_zip     ON geolocation (geolocation_zip_code_prefix);
