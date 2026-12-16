"""Gera docs/diagrama-tabelas.png (diagrama entidade-relacionamento do dataset Olist).

Estrutura e cardinalidades foram conferidas nos CSVs (chaves únicas, órfãos, 1:N).
Rodar:  python scripts/gerar_diagrama.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

SAIDA = Path(__file__).parent.parent / "docs" / "diagrama-tabelas.png"

# ---------------------------------------------------------------- tabelas
# (coluna, tipo, tag)   tag: "PK", "FK", "PK FK", "FK*" (relação lógica, sem FK real)
TABELAS = {
    "customers": ("Clientes (1 linha = 1 pedido)", "#2E7D32", [
        ("customer_id", "VARCHAR(32)", "PK"),
        ("customer_unique_id", "VARCHAR(32)", ""),
        ("customer_zip_code_prefix", "INTEGER", "FK*"),
        ("customer_city", "VARCHAR", ""),
        ("customer_state", "CHAR(2)", ""),
    ]),
    "geolocation": ("Geolocalização (sem PK)", "#2E7D32", [
        ("geolocation_zip_code_prefix", "INTEGER", "FK*"),
        ("geolocation_lat", "DOUBLE", ""),
        ("geolocation_lng", "DOUBLE", ""),
        ("geolocation_city", "VARCHAR", ""),
        ("geolocation_state", "CHAR(2)", ""),
    ]),
    "orders": ("Pedidos", "#1565C0", [
        ("order_id", "VARCHAR(32)", "PK"),
        ("customer_id", "VARCHAR(32)", "FK"),
        ("order_status", "VARCHAR", ""),
        ("order_purchase_timestamp", "TIMESTAMP", ""),
        ("order_approved_at", "TIMESTAMP", ""),
        ("order_delivered_carrier_date", "TIMESTAMP", ""),
        ("order_delivered_customer_date", "TIMESTAMP", ""),
        ("order_estimated_delivery_date", "TIMESTAMP", ""),
    ]),
    "order_items": ("Itens do pedido", "#1565C0", [
        ("order_id", "VARCHAR(32)", "PK FK"),
        ("order_item_id", "INTEGER", "PK"),
        ("product_id", "VARCHAR(32)", "FK"),
        ("seller_id", "VARCHAR(32)", "FK"),
        ("shipping_limit_date", "TIMESTAMP", ""),
        ("price", "NUMERIC(10,2)", ""),
        ("freight_value", "NUMERIC(10,2)", ""),
    ]),
    "order_payments": ("Pagamentos", "#6A1B9A", [
        ("order_id", "VARCHAR(32)", "PK FK"),
        ("payment_sequential", "INTEGER", "PK"),
        ("payment_type", "VARCHAR", ""),
        ("payment_installments", "INTEGER", ""),
        ("payment_value", "NUMERIC(10,2)", ""),
    ]),
    "order_reviews": ("Avaliações", "#6A1B9A", [
        ("review_id", "VARCHAR(32)", "PK"),
        ("order_id", "VARCHAR(32)", "PK FK"),
        ("review_score", "SMALLINT", ""),
        ("review_comment_title", "TEXT", ""),
        ("review_comment_message", "TEXT", ""),
        ("review_creation_date", "TIMESTAMP", ""),
        ("review_answer_timestamp", "TIMESTAMP", ""),
    ]),
    "products": ("Produtos", "#E65100", [
        ("product_id", "VARCHAR(32)", "PK"),
        ("product_category_name", "VARCHAR", "FK*"),
        ("product_name_lenght", "INTEGER", ""),
        ("product_description_lenght", "INTEGER", ""),
        ("product_photos_qty", "INTEGER", ""),
        ("product_weight_g", "INTEGER", ""),
        ("product_length_cm", "INTEGER", ""),
        ("product_height_cm", "INTEGER", ""),
        ("product_width_cm", "INTEGER", ""),
    ]),
    "sellers": ("Vendedores", "#E65100", [
        ("seller_id", "VARCHAR(32)", "PK"),
        ("seller_zip_code_prefix", "INTEGER", "FK*"),
        ("seller_city", "VARCHAR", ""),
        ("seller_state", "CHAR(2)", ""),
    ]),
    "product_category_name_translation": ("Tradução de categorias", "#E65100", [
        ("product_category_name", "VARCHAR", "PK"),
        ("product_category_name_english", "VARCHAR", ""),
    ]),
}

# posição do canto superior esquerdo (x, y)
POS = {
    "customers": (0.4, 19.0),
    "orders": (7.0, 19.0),
    "order_items": (13.6, 19.0),
    "products": (20.2, 19.0),
    "product_category_name_translation": (26.8, 19.0),
    "geolocation": (0.4, 12.3),
    "order_payments": (7.0, 12.3),
    "order_reviews": (13.6, 12.3),
    "sellers": (20.2, 12.3),
}

W, ROW, HEAD = 5.0, 0.44, 0.66
COR_TAG = {"PK": "#B8860B", "FK": "#1565C0", "PK FK": "#B8860B", "FK*": "#757575"}


def altura(t):
    return HEAD + ROW * len(TABELAS[t][2])


def caixa(ax, nome):
    sub, cor, cols = TABELAS[nome]
    x, y = POS[nome]
    h = altura(nome)
    ax.add_patch(FancyBboxPatch((x, y - h), W, h, boxstyle="round,pad=0,rounding_size=0.12",
                                fc="white", ec=cor, lw=2, zorder=3))
    ax.add_patch(Rectangle((x, y - HEAD), W, HEAD, fc=cor, ec=cor, zorder=4))
    titulo = nome if len(nome) < 24 else "product_category_\nname_translation"
    if "\n" in titulo:
        ax.text(x + W / 2, y - HEAD / 2, titulo, color="white", ha="center", va="center",
                fontsize=9.5, fontweight="bold", family="DejaVu Sans Mono", zorder=5, linespacing=1.0)
    else:
        ax.text(x + W / 2, y - HEAD / 2, titulo, color="white", ha="center", va="center",
                fontsize=12, fontweight="bold", family="DejaVu Sans Mono", zorder=5)
    for i, (c, tipo, tag) in enumerate(cols):
        ry = y - HEAD - ROW * (i + 0.5)
        if i % 2:
            ax.add_patch(Rectangle((x + 0.02, ry - ROW / 2), W - 0.04, ROW, fc="#F5F5F5", ec="none", zorder=3.5))
        if tag:
            ax.text(x + 0.12, ry, tag, fontsize=8, fontweight="bold", color=COR_TAG[tag],
                    va="center", family="DejaVu Sans Mono", zorder=5)
        ax.text(x + 0.78, ry, c, fontsize=10, va="center", family="DejaVu Sans Mono", zorder=5,
                fontweight="bold" if "PK" in tag else "normal")
        ax.text(x + W - 0.1, ry, tipo, fontsize=8.5, va="center", ha="right", color="#666666",
                family="DejaVu Sans Mono", zorder=5)


def linha_y(nome, i):
    """y do centro da linha i (coluna) da tabela."""
    return POS[nome][1] - HEAD - ROW * (i + 0.5)


def idx(nome, col):
    return [c for c, _, _ in TABELAS[nome][2]].index(col)


def poli(ax, pts, tracejado=False, cor="#37474F"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=cor, lw=1.8, ls="--" if tracejado else "-", zorder=2, solid_capstyle="round")


def rotulo(ax, x, y, txt, cor="#37474F"):
    ax.text(x, y, txt, fontsize=12, fontweight="bold", color=cor, ha="center", va="center", zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))


def desenhar():
    fig, ax = plt.subplots(figsize=(32.5, 17))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 32.5)
    ax.set_ylim(3.2, 20.2)
    ax.axis("off")

    ax.text(0.4, 19.95, "Olist: diagrama das tabelas e relações", fontsize=20, fontweight="bold", va="center")

    # --- linhas de relação (desenhadas antes das caixas: ficam por baixo)
    # 1) customers 1 --- N orders
    x1, y1 = POS["customers"][0] + W, linha_y("customers", idx("customers", "customer_id"))
    x2, y2 = POS["orders"][0], linha_y("orders", idx("orders", "customer_id"))
    xm = (x1 + x2) / 2
    poli(ax, [(x1, y1), (xm, y1), (xm, y2), (x2, y2)])
    rotulo(ax, x1 + 0.3, y1 + 0.28, "1"); rotulo(ax, x2 - 0.3, y2 + 0.28, "N")

    # 2) orders 1 --- N order_items
    x1, y1 = POS["orders"][0] + W, linha_y("orders", 0)
    x2, y2 = POS["order_items"][0], linha_y("order_items", 0)
    poli(ax, [(x1, y1), (x2, y2)])
    rotulo(ax, x1 + 0.3, y1 + 0.28, "1"); rotulo(ax, x2 - 0.3, y2 + 0.28, "N")

    # 3) orders 1 --- N order_payments (vertical)
    xv = POS["orders"][0] + 2.5
    yb, yt = POS["orders"][1] - altura("orders"), POS["order_payments"][1]
    poli(ax, [(xv, yb), (xv, yt)])
    rotulo(ax, xv + 0.3, yb - 0.3, "1"); rotulo(ax, xv + 0.3, yt + 0.3, "N")

    # 4) orders 1 --- N order_reviews (contorna a caixa de pagamentos)
    xs = POS["orders"][0] + W - 0.5
    xg = (POS["order_payments"][0] + W + POS["order_reviews"][0]) / 2
    yg = (yb + yt) / 2
    yr = linha_y("order_reviews", idx("order_reviews", "order_id"))
    poli(ax, [(xs, yb), (xs, yg), (xg, yg), (xg, yr), (POS["order_reviews"][0], yr)])
    rotulo(ax, xs + 0.3, yb - 0.3, "1"); rotulo(ax, POS["order_reviews"][0] - 0.3, yr + 0.28, "N")

    # 5) products 1 --- N order_items
    xi = POS["order_items"][0] + W
    yi = linha_y("order_items", idx("order_items", "product_id"))
    xp, yp = POS["products"][0], linha_y("products", 0)
    xm = xi + 1.15
    poli(ax, [(xi, yi), (xm, yi), (xm, yp), (xp, yp)])
    rotulo(ax, xi + 0.3, yi + 0.28, "N"); rotulo(ax, xp - 0.3, yp + 0.28, "1")

    # 6) sellers 1 --- N order_items
    ys_i = linha_y("order_items", idx("order_items", "seller_id"))
    xs2, ys2 = POS["sellers"][0], linha_y("sellers", 0)
    xm = xi + 0.5
    poli(ax, [(xi, ys_i), (xm, ys_i), (xm, ys2), (xs2, ys2)])
    rotulo(ax, xi + 0.25, ys_i - 0.3, "N"); rotulo(ax, xs2 - 0.3, ys2 + 0.28, "1")

    # 7) translation 1 --- N products (lógica: 2 categorias sem tradução)
    xp2 = POS["products"][0] + W
    yp2 = linha_y("products", idx("products", "product_category_name"))
    xt, yt2 = POS["product_category_name_translation"][0], linha_y("product_category_name_translation", 0)
    xm = (xp2 + xt) / 2
    poli(ax, [(xp2, yp2), (xm, yp2), (xm, yt2), (xt, yt2)], tracejado=True, cor="#757575")
    rotulo(ax, xp2 + 0.3, yp2 + 0.28, "N", "#757575"); rotulo(ax, xt - 0.3, yt2 + 0.28, "1", "#757575")

    # 8) geolocation --- customers (lógica, CEP repetido na geolocation)
    xc = POS["customers"][0] + 2.0
    yb_c, yt_g = POS["customers"][1] - altura("customers"), POS["geolocation"][1]
    poli(ax, [(xc, yb_c), (xc, yt_g)], tracejado=True, cor="#757575")
    rotulo(ax, xc + 0.3, yb_c - 0.3, "N", "#757575"); rotulo(ax, xc + 0.3, yt_g + 0.3, "N", "#757575")

    # 9) geolocation --- sellers (lógica), passa por baixo de tudo
    xs3 = POS["sellers"][0] + 2.0
    yb_s = POS["sellers"][1] - altura("sellers")
    yb_g = POS["geolocation"][1] - altura("geolocation")
    xg3 = POS["geolocation"][0] + 3.6
    ybus = 7.2
    poli(ax, [(xs3, yb_s), (xs3, ybus), (xg3, ybus), (xg3, yb_g)], tracejado=True, cor="#757575")
    rotulo(ax, xs3 + 0.3, yb_s - 0.3, "N", "#757575"); rotulo(ax, xg3 + 0.3, yb_g - 0.3, "N", "#757575")

    for t in TABELAS:
        caixa(ax, t)

    # --- legenda e observações
    ax.add_patch(FancyBboxPatch((0.4, 3.5), 31.7, 3.0, boxstyle="round,pad=0,rounding_size=0.15",
                                fc="#FAFAFA", ec="#BDBDBD", lw=1.2, zorder=1))
    ax.text(0.7, 6.15, "Legenda", fontsize=12, fontweight="bold", va="center")
    leg = [
        ("PK", "chave primária (duas colunas marcadas PK = chave composta)", "#B8860B"),
        ("FK", "chave estrangeira (relação garantida nos dados, 0 órfãos)", "#1565C0"),
        ("FK*", "relação lógica (linha tracejada): não dá pra criar FK de verdade", "#757575"),
    ]
    for i, (tag, txt, cor) in enumerate(leg):
        ax.text(0.7, 5.6 - i * 0.55, tag, fontsize=9, fontweight="bold", color=cor, family="DejaVu Sans Mono", va="center")
        ax.text(1.5, 5.6 - i * 0.55, txt, fontsize=10.5, va="center")
    ax.text(0.7, 3.95, "1 = lado \"um\"    N = lado \"muitos\"", fontsize=10.5, va="center")

    obs = [
        "O que os dados mostram",
        "• customer_id é único por PEDIDO; a pessoa é customer_unique_id (96.096 pessoas, 2.997 compraram mais de uma vez).",
        "• order_items e order_payments têm várias linhas por pedido: juntar os dois direto duplica a receita.",
        "• order_reviews: review_id repete (547 pedidos com mais de 1 avaliação), por isso a PK é (review_id, order_id).",
        "• geolocation: CEP repetido (sem PK, 261.831 linhas 100% duplicadas), então customers/sellers só se ligam por relação lógica.",
        "• 13 produtos têm categoria sem tradução (pc_gamer, portateis_cozinha_e_preparadores_de_alimentos) + 610 sem categoria.",
    ]
    ax.text(11.2, 6.15, obs[0], fontsize=12, fontweight="bold", va="center")
    for i, t in enumerate(obs[1:]):
        ax.text(11.2, 5.62 - i * 0.43, t, fontsize=10.5, va="center")

    SAIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SAIDA, dpi=80, facecolor="white")
    print("salvo em", SAIDA)


if __name__ == "__main__":
    desenhar()
