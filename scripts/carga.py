from pathlib import Path
from sqlalchemy import create_engine # type: ignore
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()


_BASE_DIR = Path(__file__).parent.parent
_DATA_DIR = _BASE_DIR / "data"
CUSTOMERS = _DATA_DIR / "archive" / "olist_customers_dataset.csv"
GEOLOCATION = _DATA_DIR / "archive" / "olist_geolocation_dataset.csv"
ORDER_ITEMS = _DATA_DIR / "archive" / "olist_order_items_dataset.csv"
ORDER_PAYMENTS = _DATA_DIR / "archive" / "olist_order_payments_dataset.csv"
ORDER_REVIEWS_DATASET = _DATA_DIR / "archive" / "olist_order_reviews_dataset.csv"
ORDERS_DATASET = _DATA_DIR / "archive" / "olist_orders_dataset.csv"
PRODUCTS_DATASET = _DATA_DIR / "archive" / "olist_products_dataset.csv"
SELLERS_DATASET = _DATA_DIR / "archive" / "olist_sellers_dataset.csv"
PRODUCT_CATEGORY_NAME_TRANSLATION = _DATA_DIR / "archive" / "product_category_name_translation.csv"



def carregar_dados():
    customers = pd.read_csv(CUSTOMERS, sep=",")
    geolocation = pd.read_csv(GEOLOCATION, sep=",")
    itens = pd.read_csv(ORDER_ITEMS, sep=",")
    payments = pd.read_csv(ORDER_PAYMENTS, sep=",")
    reviews_dataset = pd.read_csv(ORDER_REVIEWS_DATASET, sep=",")
    dataset = pd.read_csv(ORDERS_DATASET, sep=",")
    products_dataset = pd.read_csv(PRODUCTS_DATASET, sep=",")
    sellers_dataset = pd.read_csv(SELLERS_DATASET, sep=",")
    product_category_name_translation = pd.read_csv(PRODUCT_CATEGORY_NAME_TRANSLATION, sep=",")

    return customers, geolocation, itens, payments, reviews_dataset, dataset, products_dataset, sellers_dataset, product_category_name_translation

# 

def salvar_dados_banco():
    engine = create_engine(os.environ["DATABASE_URL"])
    (customers, geolocation, itens, payments, reviews,
     orders, products, sellers, traducao) = carregar_dados()

    # datas: o CSV traz texto, o banco espera TIMESTAMP
    for col in ["order_purchase_timestamp", "order_approved_at",
                "order_delivered_carrier_date", "order_delivered_customer_date",
                "order_estimated_delivery_date"]:
        orders[col] = pd.to_datetime(orders[col])
    itens["shipping_limit_date"] = pd.to_datetime(itens["shipping_limit_date"])
    for col in ["review_creation_date", "review_answer_timestamp"]:
        reviews[col] = pd.to_datetime(reviews[col])

    # geolocation tem ~262 mil linhas 100% duplicadas
    geolocation = geolocation.drop_duplicates()

    # ordem: pais antes dos filhos (por causa das chaves estrangeiras)
    tabelas = [
        ("customers", customers),
        ("geolocation", geolocation),
        ("sellers", sellers),
        ("products", products),
        ("product_category_name_translation", traducao),
        ("orders", orders),
        ("order_items", itens),
        ("order_payments", payments),
        ("order_reviews", reviews),
    ]
    for nome, df in tabelas:
        df.to_sql(nome, engine, if_exists="append", index=False,
                  chunksize=10_000, method="multi")
        print(f"{nome}: {len(df)} linhas gravadas")

salvar_dados_banco()