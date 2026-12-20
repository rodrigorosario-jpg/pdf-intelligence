# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Gera o conjunto de avaliação: PDFs sintéticos de layouts variados, cada um com o gabarito.

Dois conjuntos, com modelos de layout DIFERENTES:
- ``dev``: usado durante o desenvolvimento (pode ser olhado e depurado).
- ``holdout``: layouts que o desenvolvimento não viu. Só é medido no fim; é ele que diz
  se a solução generaliza. Não ajuste código olhando para estes arquivos.

Uso: python benchmarks/generate_dataset.py --out benchmarks/datasets/generated
"""

from __future__ import annotations

import argparse
import io
import json
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pypdfium2 as pdfium
from PIL import ImageFilter
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

NOUNS = [
    "Sofá",
    "Poltrona",
    "Mesa",
    "Cadeira",
    "Banqueta",
    "Aparador",
    "Cômoda",
    "Rack",
    "Pufe",
    "Estante",
    "Cabeceira",
    "Buffet",
    "Banco",
    "Criado-mudo",
    "Escrivaninha",
]
NAMES = [
    "Aurora",
    "Brisa",
    "Cedro",
    "Duna",
    "Ébano",
    "Figo",
    "Gaia",
    "Hera",
    "Ipê",
    "Jade",
    "Lírio",
    "Musgo",
    "Nogal",
    "Oliva",
    "Pinho",
    "Quina",
    "Rosa",
    "Sálvia",
    "Tália",
    "Urca",
    "Vime",
    "Zinco",
]
CONFIGS = ["2 lugares", "3 lugares", "Única", "Com braços", "Sem braços", "Pequena", "Média", "Grande"]
FINISHES = ["Freijó", "Nogueira", "Carvalho", "Laca branca", "Preto fosco", "Imbuia"]
GRADES = ["Grade 1", "Grade 2", "Grade 3", "Couro"]


@dataclass
class GtItem:
    product_code: str | None
    product_name: str
    variation: list[str]
    dimensions: str | None
    price: str | None  # "1234.50" (decimal com ponto) ou None
    availability: str  # priced | on_request | unavailable
    valid_until: str | None = None
    valid_from: str | None = None
    expect_review: bool = False  # armadilha: a linha precisa ir para conferência


@dataclass
class Doc:
    doc_id: str
    split: str
    doc_type: str
    complexity: str
    description: str
    items: list[GtItem] = field(default_factory=list)


def brl(value: float) -> str:
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def usd(value: float) -> str:
    return f"{value:,.2f}"


def gt_price(value: float) -> str:
    return f"{value:.2f}"


class Catalog:
    """Produtos aleatórios, mas reproduzíveis pela semente."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        self._used: set[str] = set()

    def product(self) -> tuple[str, str]:
        while True:
            name = f"{self.rng.choice(NOUNS)} {self.rng.choice(NAMES)}"
            if name not in self._used:
                self._used.add(name)
                prefix = name.split()[1][:3].upper().replace("É", "E").replace("Á", "A")
                return name, f"{prefix}-{self.rng.randint(10, 99)}"

    def dims(self) -> str:
        return f"{self.rng.randint(40, 240)} × {self.rng.randint(40, 110)} × {self.rng.randint(40, 100)}"

    def base_price(self) -> float:
        return float(self.rng.randint(80, 1800) * 10)


# ----------------------------------------------------------------------------- desenho


def header_block(c: canvas.Canvas, supplier: str, number: int, y: float = 800) -> None:
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, y, supplier)
    c.setFont("Helvetica", 9)
    c.drawString(40, y - 16, f"Tabela de preços nº {number} · vigência a partir de 01/02/2027")


def grid_rows(
    cat: Catalog, n_products: int, columns: list[str], with_dims: bool = True, traps: bool = False
) -> list[tuple[str, str, str, str, list[float | str]]]:
    """Linhas (código, produto, configuração, medidas, preços por coluna)."""
    rows = []
    for _ in range(n_products):
        name, code = cat.product()
        for k, config in enumerate(cat.rng.sample(CONFIGS, cat.rng.randint(1, 3))):
            base = cat.base_price() * (1 + 0.3 * k)
            prices: list[float | str] = [round(base * (1 + 0.07 * i), -1) for i in range(len(columns))]
            if cat.rng.random() < 0.12:
                prices[-1] = "sob consulta"
            if cat.rng.random() < 0.10:
                prices[cat.rng.randrange(len(prices))] = "—"
            rows.append(
                (f"{code}{k + 1}" if k else code, name, config, cat.dims() if with_dims else "", prices)
            )
    if traps and rows:
        r = rows[len(rows) // 2]
        if isinstance(r[4][1], float):
            r[4][1] = round(r[4][1] / 10, 2)  # dígito faltando: precisa ir para conferência
    return rows


def gt_from_grid(
    rows: list[tuple[str, str, str, str, list[float | str]]],
    columns: list[str],
    traps: bool = False,
    with_code: bool = True,
) -> list[GtItem]:
    items = []
    trap_row = len(rows) // 2 if traps else -1
    for idx, (code, name, config, dims, prices) in enumerate(rows):
        for col, price in zip(columns, prices, strict=True):
            availability = "priced"
            value = None
            if price == "sob consulta":
                availability = "on_request"
            elif price == "—":
                availability = "unavailable"
            else:
                value = gt_price(float(price))
            variation = [config, col] if len(columns) > 1 else [config]
            items.append(
                GtItem(
                    code if with_code else None,
                    name,
                    variation,
                    dims or None,
                    value,
                    availability,
                    expect_review=(idx == trap_row and col == columns[1]),
                )
            )
    return items


def fmt(price: float | str, money: Callable[[float], str]) -> str:
    return price if isinstance(price, str) else money(price)


def draw_grid(
    c: canvas.Canvas,
    rows: list[tuple[str, str, str, str, list[float | str]]],
    header: list[str],
    x_text: list[float],
    x_prices: list[float],
    y: float,
    page_h: float,
    money: Callable[[float], str] = brl,
    repeat_name: bool = False,
    size: float = 8.5,
    rules: bool = False,
    show_code: bool = True,
) -> float:
    def draw_header(y0: float) -> None:
        c.setFont("Helvetica-Bold", size)
        for x, h in zip(x_text, header[: len(x_text)], strict=True):
            c.drawString(x, y0, h)
        for x, h in zip(x_prices, header[len(x_text) :], strict=True):
            c.drawRightString(x, y0, h)
        if rules:
            c.line(x_text[0] - 4, y0 - 4, x_prices[-1] + 4, y0 - 4)

    draw_header(y)
    y -= 20
    last_name = ""
    for code, name, config, dims, prices in rows:
        if y < 70:
            c.setFont("Helvetica-Oblique", 7)
            c.drawString(x_text[0], 50, "continua na próxima página")
            c.showPage()
            y = page_h - 60
            draw_header(y)
            y -= 20
        c.setFont("Helvetica", size)
        cells = ([code] if show_code else []) + [
            name if (repeat_name or name != last_name) else "",
            config,
            dims,
        ]
        for x, text in zip(x_text, cells, strict=False):
            c.drawString(x, y, text)
        for x, price in zip(x_prices, prices, strict=True):
            c.drawRightString(x, y, fmt(price, money))
        if rules:
            c.setLineWidth(0.3)
            c.line(x_text[0] - 4, y - 5, x_prices[-1] + 4, y - 5)
        last_name = name
        y -= 18
    return y


def rasterize(
    pdf_bytes: bytes, dpi: int = 200, noise: float = 0.0, blur: float = 0.0, skew: float = 0.0, seed: int = 0
) -> bytes:
    """Transforma cada página em imagem (como um escaneamento) e devolve um PDF só de imagens."""
    rng = random.Random(seed)
    src = pdfium.PdfDocument(pdf_bytes)
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4)
    for page in src:
        w, h = page.get_size()
        img = page.render(scale=dpi / 72, grayscale=True).to_pil().convert("L")
        if skew:
            img = img.rotate(skew, expand=False, fillcolor=255)
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(blur))
        if noise:
            px = img.load()
            for _ in range(int(img.width * img.height * noise)):
                px[rng.randrange(img.width), rng.randrange(img.height)] = rng.choice((0, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        c.setPageSize((w, h))
        c.drawImage(ImageReader(io.BytesIO(buf.getvalue())), 0, 0, w, h)
        c.showPage()
    c.save()
    return out.getvalue()


# ----------------------------------------------------------------------------- modelos (dev)


def t_grid_grades(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    rows = grid_rows(cat, 12, GRADES, traps=True)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    _w, h = landscape(A4)
    header_block(c, "Móveis Serra Alta", 12, y=h - 40)
    draw_grid(
        c,
        rows,
        ["Código", "Produto", "Configuração", "Medidas (cm)", *GRADES],
        [40, 100, 250, 360],
        [560, 640, 720, 800],
        h - 90,
        h,
    )
    c.save()
    doc = Doc(
        f"dev_grid_grades_{seed}",
        "dev",
        "native_table_multipage",
        "medium",
        "Grade de preços por tecido, nome só na 1ª linha, continua em outra página",
        gt_from_grid(rows, GRADES, traps=True),
    )
    return buf.getvalue(), doc


def t_simple_ref_valor(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    rows = grid_rows(cat, 14, ["Valor"], with_dims=False)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Casa Rio Doce", 3)
    draw_grid(
        c,
        rows,
        ["Ref.", "Descrição", "Modelo", "", "Valor (R$)"],
        [40, 110, 300, 400],
        [550],
        740,
        A4[1],
        repeat_name=True,
    )
    c.save()
    return buf.getvalue(), Doc(
        f"dev_ref_valor_{seed}",
        "dev",
        "native_table",
        "low",
        "Ref. / Descrição / Valor, uma coluna de preço",
        gt_from_grid(rows, ["Valor"]),
    )


def t_us_format(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    cols = ["Fabric A", "Fabric B", "Leather"]
    rows = grid_rows(cat, 10, cols)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    _w, h = landscape(A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 40, "Atlantic Home Imports — Price list")
    draw_grid(
        c,
        rows,
        ["SKU", "Item", "Size", "Dimensions", *cols],
        [40, 110, 260, 360],
        [600, 690, 780],
        h - 90,
        h,
        money=usd,
    )
    c.save()
    return buf.getvalue(), Doc(
        f"dev_us_format_{seed}",
        "dev",
        "native_table_unknown_terms",
        "medium",
        "Cabeçalhos em inglês e número no formato 1,234.56",
        gt_from_grid(rows, cols),
    )


def t_ruled_rs(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    cols = ["Preço"]
    rows = grid_rows(cat, 12, cols)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Estúdio Madeira Viva", 8)
    draw_grid(
        c,
        rows,
        ["Cód.", "Produto", "Versão", "Medidas", "Preço"],
        [40, 90, 250, 350],
        [555],
        740,
        A4[1],
        money=lambda v: "R$ " + brl(v),
        rules=True,
    )
    c.save()
    return buf.getvalue(), Doc(
        f"dev_ruled_rs_{seed}",
        "dev",
        "native_table",
        "low",
        "Tabela com linhas desenhadas e 'R$' dentro da célula",
        gt_from_grid(rows, cols),
    )


def t_extra_numeric(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    cols = ["Preço"]
    rows = grid_rows(cat, 12, cols, with_dims=False)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Distribuidora Vale Verde", 21)
    c.setFont("Helvetica-Bold", 8.5)
    for x, t in zip([40, 100, 260], ["Código", "Produto", "Modelo"], strict=True):
        c.drawString(x, 740, t)
    for x, t in zip([400, 460, 555], ["IPI %", "Qtd. cx", "Preço"], strict=True):
        c.drawRightString(x, 740, t)
    y = 720
    c.setFont("Helvetica", 8.5)
    for code, name, config, _dims, prices in rows:
        c.drawString(40, y, code)
        c.drawString(100, y, name)
        c.drawString(260, y, config)
        c.drawRightString(400, y, "5,00")
        c.drawRightString(460, y, str(cat.rng.choice([1, 2, 4])))
        c.drawRightString(555, y, fmt(prices[0], brl))
        y -= 18
    c.save()
    return buf.getvalue(), Doc(
        f"dev_extra_numeric_{seed}",
        "dev",
        "native_table",
        "medium",
        "Colunas numéricas que não são preço (IPI %, quantidade)",
        gt_from_grid(rows, cols),
    )


def t_cards_leaders(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Ateliê Tramas", 4)
    items: list[GtItem] = []
    for col, x in enumerate((40, 310)):
        y = 750
        for _ in range(3):
            name, code = cat.product()
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x, y, name)
            y -= 16
            for g in range(cat.rng.randint(1, 2)):
                gcode = f"{code}{g}" if g else code
                dims = cat.dims()
                c.setFont("Helvetica-Bold", 8.5)
                c.drawString(x, y, f"{gcode} · {dims} cm")
                y -= 14
                for fin in cat.rng.sample(FINISHES, 3):
                    price = cat.base_price()
                    c.setFont("Helvetica", 9)
                    c.drawString(x + 6, y, fin)
                    label = f"R$ {brl(price)}"
                    start = x + 12 + c.stringWidth(fin, "Helvetica", 9)
                    end = x + 246 - c.stringWidth(label, "Helvetica", 9)
                    c.drawString(
                        start, y, ". " * max(0, int((end - start) / c.stringWidth(". ", "Helvetica", 9)))
                    )
                    c.drawRightString(x + 250, y, label)
                    items.append(GtItem(gcode, name, [fin], dims, gt_price(price), "priced"))
                    y -= 13
                y -= 4
            y -= 14
        _ = col
    c.save()
    return buf.getvalue(), Doc(
        f"dev_cards_{seed}",
        "dev",
        "native_list_two_columns",
        "high",
        "Cartões em duas colunas, com pontilhado entre o nome e o preço",
        items,
    )


def t_side_by_side(seed: int) -> tuple[bytes, Doc]:
    cat = Catalog(seed)
    left = grid_rows(cat, 6, ["Preço"], with_dims=False)
    right = grid_rows(cat, 6, ["Preço"], with_dims=False)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Oficina Norte", 9)
    draw_grid(c, left, ["Código", "Produto", "Modelo", "Preço"], [40, 85, 175], [285], 740, A4[1])
    draw_grid(c, right, ["Código", "Produto", "Modelo", "Preço"], [310, 355, 445], [555], 740, A4[1])
    c.save()
    return buf.getvalue(), Doc(
        f"dev_side_by_side_{seed}",
        "dev",
        "native_table_side_by_side",
        "high",
        "Duas tabelas lado a lado na mesma página",
        gt_from_grid(left, ["Preço"]) + gt_from_grid(right, ["Preço"]),
    )


def t_scanned_grid(seed: int) -> tuple[bytes, Doc]:
    native, doc = t_simple_ref_valor(seed)
    doc.doc_id, doc.doc_type, doc.complexity = f"dev_scanned_{seed}", "scanned_table", "medium"
    doc.description = "Tabela simples escaneada (imagem limpa, 200 dpi)"
    return rasterize(native, dpi=200, seed=seed), doc


def t_rotated(seed: int) -> tuple[bytes, Doc]:
    native, doc = t_simple_ref_valor(seed)
    reader = pdfium.PdfDocument(native)
    for page in reader:
        page.set_rotation(90)
    out = io.BytesIO()
    reader.save(out)
    doc.doc_id, doc.doc_type, doc.complexity = f"dev_rotated_{seed}", "native_table_rotated", "high"
    doc.description = "Página com rotação de 90° no PDF"
    return out.getvalue(), doc


# ----------------------------------------------------------------------------- modelos (holdout)


def h_variation_rows(seed: int) -> tuple[bytes, Doc]:
    """Uma linha por acabamento, produto agrupado; colunas e nomes que o dev não usa."""
    cat = Catalog(seed)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, 800, "LISTA DE PREÇOS — Marcenaria Horizonte")
    c.setFont("Helvetica", 8)
    c.drawString(40, 786, "Valores unitários em reais. Válida a partir de 15/03/2027.")
    c.setFont("Helvetica-Bold", 9)
    for x, t in ((40, "Artigo"), (120, "Nome do produto"), (300, "Acabamento")):
        c.drawString(x, 760, t)
    c.drawRightString(555, 760, "Valor unit. (R$)")
    y = 740
    items = []
    for _ in range(10):
        name, code = cat.product()
        code = str(cat.rng.randint(10000, 99999))
        for j, fin in enumerate(cat.rng.sample(FINISHES, 3)):
            price = cat.base_price()
            c.setFont("Helvetica", 9)
            if j == 0:
                c.drawString(40, y, code)
                c.drawString(120, y, name)
            c.drawString(300, y, fin)
            c.drawRightString(555, y, brl(price))
            items.append(GtItem(code, name, [fin], None, gt_price(price), "priced"))
            y -= 15
        y -= 6
    c.save()
    return buf.getvalue(), Doc(
        f"holdout_variation_rows_{seed}",
        "holdout",
        "native_table_unknown_terms",
        "medium",
        "Código numérico, uma linha por acabamento, cabeçalhos novos",
        items,
    )


def h_two_line_header(seed: int) -> tuple[bytes, Doc]:
    """Cabeçalho em dois níveis ('Tecidos' sobre A/B/C/D) e 6 colunas de preço."""
    cat = Catalog(seed)
    cols = ["A", "B", "C", "D", "Couro natural", "Couro eco"]
    rows = grid_rows(cat, 9, cols, traps=True)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    _w, h = landscape(A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 40, "Estofados Pampa — tabela 2027")
    c.setFont("Helvetica-Bold", 8)
    c.drawString(470, h - 78, "Tecidos")
    c.drawString(700, h - 78, "Couros")
    draw_grid(
        c,
        rows,
        ["Ref", "Modelo", "Composição", "L × P × A", *cols],
        [40, 95, 230, 330],
        [480, 530, 580, 630, 715, 790],
        h - 92,
        h,
        size=8,
    )
    c.save()
    return buf.getvalue(), Doc(
        f"holdout_two_line_header_{seed}",
        "holdout",
        "native_table_wide",
        "high",
        "Cabeçalho em dois níveis, 6 colunas de preço",
        gt_from_grid(rows, cols, traps=True),
    )


def h_low_quality_scan(seed: int) -> tuple[bytes, Doc]:
    native, doc = t_grid_grades(seed)
    doc.doc_id, doc.split, doc.doc_type, doc.complexity = (
        f"holdout_low_quality_scan_{seed}",
        "holdout",
        "scanned_low_quality",
        "high",
    )
    doc.description = "Grade escaneada a 150 dpi, com ruído, borrão e 1,2° de inclinação"
    return rasterize(native, dpi=150, noise=0.004, blur=0.6, skew=1.2, seed=seed), doc


def h_mixed_page(seed: int) -> tuple[bytes, Doc]:
    """Cabeçalho em texto e a tabela colada como imagem na mesma página."""
    table_pdf, doc = t_ruled_rs(seed)
    img = pdfium.PdfDocument(table_pdf)[0].render(scale=200 / 72, grayscale=True).to_pil()
    img = img.crop((0, int(img.height * 0.08), img.width, img.height))
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, 800, "Comercial Lago Azul — catálogo")
    png = io.BytesIO()
    img.save(png, format="PNG")
    c.drawImage(ImageReader(io.BytesIO(png.getvalue())), 0, 0, A4[0], A4[1] * 0.92)
    c.save()
    doc.doc_id, doc.split, doc.doc_type, doc.complexity = (
        f"holdout_mixed_{seed}",
        "holdout",
        "mixed_page",
        "high",
    )
    doc.description = "Página mista: título em texto, tabela como imagem"
    return buf.getvalue(), doc


def h_graphics_and_codes(seed: int) -> tuple[bytes, Doc]:
    """Tabela com fotos (retângulos cinza) ao lado de cada produto e um gráfico decorativo."""
    cat = Catalog(seed)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(40, 800, "Galeria Ponto Fixo")
    c.setFillGray(0.85)
    for i, hgt in enumerate((30, 50, 20, 60)):
        c.rect(400 + i * 30, 770, 20, hgt, fill=1, stroke=0)
    c.setFillGray(0)
    c.setFont("Helvetica-Bold", 9)
    for x, t in ((110, "Item"), (280, "Descrição"), (400, "Dimensões")):
        c.drawString(x, 740, t)
    c.drawRightString(555, 740, "Preço R$")
    y = 700
    items = []
    for _ in range(8):
        name, code = cat.product()
        dims = cat.dims()
        price = cat.base_price()
        c.setFillGray(0.8)
        c.rect(40, y - 8, 55, 40, fill=1, stroke=0)
        c.setFillGray(0)
        c.setFont("Helvetica", 9)
        c.drawString(110, y + 10, code)
        c.drawString(110, y - 2, name)
        finish = cat.rng.choice(FINISHES)
        c.drawString(280, y + 4, finish)
        c.drawString(400, y + 4, dims)
        c.drawRightString(555, y + 4, brl(price))
        items.append(GtItem(code, name, [finish], dims, gt_price(price), "priced"))
        y -= 52
    c.save()
    return buf.getvalue(), Doc(
        f"holdout_graphics_{seed}",
        "holdout",
        "native_table_with_images",
        "high",
        "Fotos ao lado de cada linha, código e nome empilhados, gráfico decorativo",
        items,
    )


# ----------------------------------------------------------------------------- modelos (holdout 2)
# Escritos DEPOIS da primeira validação cega, que já tinha sido usada para corrigir o código.
# Layouts novos, nunca rodados durante o desenvolvimento: medem a generalização de novo.

EN_FINISHES = ["Oak", "Walnut", "Black ash", "White lacquer", "Teak"]


def h2_en_catalog(seed: int) -> tuple[bytes, Doc]:
    """Catálogo em inglês, em lista, em duas páginas, preço em dólar sem pontilhado."""
    cat = Catalog(seed)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 800, "Northwind Furniture Co. — Trade price list 2027")
    c.setFont("Helvetica", 8)
    c.drawString(50, 786, "All prices in USD, ex works. Effective from 01/03/2027.")
    items: list[GtItem] = []
    y = 755
    for _ in range(10):
        if y < 150:
            c.showPage()
            y = 790
        name, code = cat.product()
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, name)
        y -= 15
        dims = cat.dims()
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(50, y, f"{code} · {dims} cm")
        y -= 14
        for fin in cat.rng.sample(EN_FINISHES, 3):
            price = cat.base_price()
            c.setFont("Helvetica", 9)
            c.drawString(62, y, fin)
            c.drawRightString(330, y, f"$ {usd(price)}")
            items.append(GtItem(code, name, [fin], dims, gt_price(price), "priced"))
            y -= 12
        y -= 14
    c.save()
    return buf.getvalue(), Doc(
        f"holdout2_en_catalog_{seed}",
        "holdout2",
        "native_list_english",
        "medium",
        "Catálogo em inglês, lista sem pontilhado, US$, duas páginas",
        items,
    )


def h2_wide_no_codes(seed: int, scanned: bool = False) -> tuple[bytes, Doc]:
    """Sem coluna de código, nome repetido em toda linha, coluna de observação depois dos preços."""
    cat = Catalog(seed)
    cols = ["Tecido A", "Tecido B", "Couro"]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    _w, h = landscape(A4)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(40, h - 45, "Casa Alpina Estofados")
    c.setFont("Helvetica", 8)
    c.drawString(40, h - 60, "Tabela de preços nº 3 — vigência a partir de 10/03/2027 — valores em R$")
    c.setFont("Helvetica-Bold", 8.5)
    x_text = [40, 200]
    x_price = [430, 510, 590]
    for x, t in zip(x_text, ["Produto", "Acabamento"], strict=True):
        c.drawString(x, h - 90, t)
    for x, t in zip(x_price, cols, strict=True):
        c.drawRightString(x, h - 90, t)
    c.drawString(640, h - 90, "Obs.")
    items: list[GtItem] = []
    y = h - 108
    notes = ["", "", "pronta entrega", "", "prazo 60 dias"]
    for _ in range(8):
        name, _code = cat.product()
        for fin in cat.rng.sample(FINISHES, 2):
            base = cat.base_price()
            prices: list[float | str] = [round(base * (1 + 0.1 * i), -1) for i in range(len(cols))]
            if cat.rng.random() < 0.15:
                prices[-1] = "—"
            c.setFont("Helvetica", 8.5)
            c.drawString(40, y, name)
            c.drawString(200, y, fin)
            for x, p in zip(x_price, prices, strict=True):
                c.drawRightString(x, y, fmt(p, brl))
            if not scanned:
                c.drawString(640, y, cat.rng.choice(notes))
            for col, p in zip(cols, prices, strict=True):
                avail = "unavailable" if p == "—" else "priced"
                value = None if p == "—" else gt_price(float(p))
                items.append(GtItem(None, name, [fin, col], None, value, avail))
            y -= 13
    c.save()
    kind = "scanned_table_no_codes" if scanned else "native_table_no_codes"
    pdf = buf.getvalue()
    if scanned:
        pdf = rasterize(pdf, dpi=200, noise=0.01, seed=seed)
    return pdf, Doc(
        f"holdout2_{'scanned_' if scanned else ''}wide_no_codes_{seed}",
        "holdout2",
        kind,
        "high" if scanned else "medium",
        "Paisagem, sem código, nome repetido, coluna de observação" + (" (escaneada)" if scanned else ""),
        items,
    )


def h2_scanned_wide(seed: int) -> tuple[bytes, Doc]:
    return h2_wide_no_codes(seed, scanned=True)


def h2_three_columns(seed: int) -> tuple[bytes, Doc]:
    """Três tabelinhas lado a lado, cada uma sob um título de categoria; um preço por produto."""
    cat = Catalog(seed)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    header_block(c, "Mobília Três Rios", 5)
    items: list[GtItem] = []
    for x0, category in ((40, "Salas"), (225, "Quartos"), (410, "Escritório")):
        c.setFont("Helvetica-Bold", 10)
        c.drawString(x0, 745, category)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(x0, 728, "Ref.")
        c.drawString(x0 + 40, 728, "Descrição")
        c.drawRightString(x0 + 165, 728, "R$")
        y = 714
        for _ in range(9):
            name, code = cat.product()
            price = cat.base_price()
            c.setFont("Helvetica", 7.5)
            c.drawString(x0, y, code)
            c.drawString(x0 + 40, y, name)
            c.drawRightString(x0 + 165, y, brl(price))
            items.append(GtItem(code, name, [], None, gt_price(price), "priced"))
            y -= 12
    c.save()
    return buf.getvalue(), Doc(
        f"holdout2_three_columns_{seed}",
        "holdout2",
        "native_table_three_columns",
        "medium",
        "Três tabelas estreitas lado a lado, com título de categoria",
        items,
    )


DEV: list[Callable[[int], tuple[bytes, Doc]]] = [
    t_grid_grades,
    t_simple_ref_valor,
    t_us_format,
    t_ruled_rs,
    t_extra_numeric,
    t_cards_leaders,
    t_side_by_side,
    t_scanned_grid,
    t_rotated,
]
HOLDOUT: list[Callable[[int], tuple[bytes, Doc]]] = [
    h_variation_rows,
    h_two_line_header,
    h_low_quality_scan,
    h_mixed_page,
    h_graphics_and_codes,
]
HOLDOUT2: list[Callable[[int], tuple[bytes, Doc]]] = [
    h2_en_catalog,
    h2_wide_no_codes,
    h2_scanned_wide,
    h2_three_columns,
]
HOLDOUT2_SEEDS = (3, 4)


def generate(out: Path, seeds: tuple[int, ...] = (1, 2)) -> list[Doc]:
    out.mkdir(parents=True, exist_ok=True)
    docs: list[Doc] = []
    groups = ((DEV, seeds), (HOLDOUT, seeds), (HOLDOUT2, HOLDOUT2_SEEDS))
    for templates, template_seeds in groups:
        for template in templates:
            for seed in template_seeds:
                pdf_bytes, doc = template(seed)
                (out / f"{doc.doc_id}.pdf").write_bytes(pdf_bytes)
                (out / f"{doc.doc_id}.json").write_text(
                    json.dumps(asdict(doc), ensure_ascii=False, indent=1), encoding="utf-8"
                )
                docs.append(doc)
    return docs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "datasets" / "generated"
    )
    args = parser.parse_args()
    docs = generate(args.out)
    print(f"{len(docs)} documentos em {args.out}")


if __name__ == "__main__":
    main()
