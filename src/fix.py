"""Automatyczne poprawki feedu tam, gdzie mozna je bezpiecznie zastosowac."""

from __future__ import annotations

import copy
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from .audit import TITLE_MAX, VALID_AVAILABILITY
from .parse_feed import FIELDS, Product

# Mapowanie typowych wariantow dostepnosci na wartosci Google.
AVAILABILITY_MAP = {
    "in stock": "in_stock",
    "instock": "in_stock",
    "available": "in_stock",
    "dostepny": "in_stock",
    "dostepne": "in_stock",
    "tak": "in_stock",
    "yes": "in_stock",
    "true": "in_stock",
    "1": "in_stock",
    "out of stock": "out_of_stock",
    "outofstock": "out_of_stock",
    "niedostepny": "out_of_stock",
    "brak": "out_of_stock",
    "nie": "out_of_stock",
    "no": "out_of_stock",
    "false": "out_of_stock",
    "0": "out_of_stock",
    "preorder": "preorder",
    "pre-order": "preorder",
    "przedsprzedaz": "preorder",
    "backorder": "backorder",
}

CONDITION_MAP = {
    "nowy": "new",
    "nowe": "new",
    "brand new": "new",
    "n": "new",
    "uzywany": "used",
    "uzywane": "used",
    "u": "used",
    "odnowiony": "refurbished",
    "refurb": "refurbished",
}

# Popularne marki do wykrycia w tytule (rozszerzalne).
KNOWN_BRANDS = [
    "Samsung",
    "Apple",
    "Sony",
    "LG",
    "Xiaomi",
    "Huawei",
    "Dell",
    "HP",
    "Lenovo",
    "Asus",
    "Acer",
    "Bosch",
    "Philips",
    "Nike",
    "Adidas",
    "Logitech",
    "Canon",
    "Nikon",
    "JBL",
    "Nokia",
    "Motorola",
]


@dataclass
class FixLogEntry:
    product_id: str
    field: str
    old: str
    new: str
    note: str


def _fix_availability(val: str) -> str | None:
    key = re.sub(r"\s+", " ", val.strip().lower())
    if key in VALID_AVAILABILITY:
        return None
    return AVAILABILITY_MAP.get(key)


def _fix_condition(val: str) -> str | None:
    key = val.strip().lower()
    if key in {"new", "used", "refurbished"}:
        return None
    return CONDITION_MAP.get(key)


def _brand_from_title(title: str) -> str | None:
    for b in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(b)}\b", title, re.I):
            return b
    return None


def fix_product(p: Product) -> tuple[Product, list[FixLogEntry]]:
    out = copy.deepcopy(p)
    pid = out.id or "(brak id)"
    log: list[FixLogEntry] = []

    def rec(field, old, new, note):
        log.append(FixLogEntry(pid, field, old, new, note))

    # brand z tytulu
    if not out.brand and out.title:
        b = _brand_from_title(out.title)
        if b:
            rec("brand", "", b, "Marka wyprowadzona z tytulu")
            out.brand = b

    # availability
    if out.availability:
        fixed = _fix_availability(out.availability)
        if fixed:
            rec("availability", out.availability, fixed, "Zmapowano na wartosc Google")
            out.availability = fixed
    elif not out.availability:
        rec("availability", "", "in_stock", "Domyslnie in_stock (zweryfikuj recznie)")
        out.availability = "in_stock"

    # condition
    if out.condition:
        fixed = _fix_condition(out.condition)
        if fixed:
            rec("condition", out.condition, fixed, "Zmapowano na wartosc Google")
            out.condition = fixed

    # title trim
    if len(out.title) > TITLE_MAX:
        trimmed = out.title[:TITLE_MAX].rstrip()
        rec("title", out.title, trimmed, f"Przyciety do {TITLE_MAX} znakow")
        out.title = trimmed

    # title uzupelnienie o marke gdy krotki
    if (
        out.title
        and out.brand
        and len(out.title) < 15
        and out.brand.lower() not in out.title.lower()
    ):
        new_title = f"{out.brand} {out.title}".strip()
        rec("title", out.title, new_title, "Dodano marke na poczatek tytulu")
        out.title = new_title

    return out, log


def fix_feed(products: list[Product]) -> tuple[list[Product], list[FixLogEntry]]:
    fixed: list[Product] = []
    log: list[FixLogEntry] = []
    for p in products:
        fp, flog = fix_product(p)
        fixed.append(fp)
        log.extend(flog)
    return fixed, log


def write_csv(products: list[Product], path: str | Path) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for p in products:
            w.writerow(p.as_dict())
    return path


def write_xml(
    products: list[Product],
    path: str | Path,
    title: str = "Feed",
    link: str = "https://fluxlab.pl",
) -> Path:
    path = Path(path)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">',
        "<channel>",
        f"<title>{escape(title)}</title>",
        f"<link>{escape(link)}</link>",
        "<description>Feed poprawiony przez merchant-feed-audit (FluxLab)</description>",
    ]
    for p in products:
        parts.append("<item>")
        for fld in FIELDS:
            val = getattr(p, fld)
            if val:
                parts.append(f"<g:{fld}>{escape(str(val))}</g:{fld}>")
        parts.append("</item>")
    parts.append("</channel></rss>")
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def write_log_csv(log: list[FixLogEntry], path: str | Path) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "field", "old", "new", "note"])
        for e in log:
            w.writerow([e.product_id, e.field, e.old, e.new, e.note])
    return path
