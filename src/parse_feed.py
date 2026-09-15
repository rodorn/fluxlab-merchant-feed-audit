"""Wczytywanie feedow produktowych i normalizacja do wspolnego modelu.

Obsluguje:
- Google Merchant XML (RSS 2.0 z namespace g:)
- CSV (naglowki z prefiksem g: lub bez, dowolna kolejnosc)
"""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict
from pathlib import Path

G_NS = "http://base.google.com/ns/1.0"

# Pola wspolnego modelu produktu.
FIELDS = [
    "id",
    "title",
    "description",
    "price",
    "gtin",
    "brand",
    "condition",
    "availability",
    "image_link",
    "google_product_category",
    "link",
]


@dataclass
class Product:
    id: str = ""
    title: str = ""
    description: str = ""
    price: str = ""
    gtin: str = ""
    brand: str = ""
    condition: str = ""
    availability: str = ""
    image_link: str = ""
    google_product_category: str = ""
    link: str = ""
    # dodatkowe pola nie wchodzace do modelu podstawowego
    extra: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        d = asdict(self)
        d.pop("extra", None)
        return d


def _clean(text) -> str:
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def _normalize_key(key: str) -> str:
    """Mapuje nazwe kolumny/tagu na pole modelu."""
    k = key.strip().lower()
    k = k.replace("g:", "").replace(" ", "_").replace("-", "_")
    aliases = {
        "product_id": "id",
        "item_id": "id",
        "mpn_gtin": "gtin",
        "image": "image_link",
        "imagelink": "image_link",
        "product_type": "google_product_category",
        "google_category": "google_product_category",
        "url": "link",
        "product_url": "link",
    }
    return aliases.get(k, k)


def parse_xml(text: str) -> list[Product]:
    """Parsuje Google Merchant RSS 2.0 (namespace g:)."""
    root = ET.fromstring(text)
    products: list[Product] = []
    for item in root.iter("item"):
        data: dict = {}
        extra: dict = {}
        for child in item:
            tag = child.tag
            if tag.startswith("{"):
                # {namespace}local -> local
                tag = tag.split("}", 1)[1]
            key = _normalize_key(tag)
            val = _clean(child.text)
            if key in FIELDS:
                data[key] = val
            else:
                extra[key] = val
        products.append(Product(**data, extra=extra))
    return products


def parse_csv(text: str) -> list[Product]:
    """Parsuje CSV. Autodetekcja separatora (, ; lub tab)."""
    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    products: list[Product] = []
    for row in reader:
        data: dict = {}
        extra: dict = {}
        for raw_key, raw_val in row.items():
            if raw_key is None:
                continue
            key = _normalize_key(raw_key)
            val = _clean(raw_val)
            if key in FIELDS:
                data[key] = val
            else:
                extra[key] = val
        products.append(Product(**data, extra=extra))
    return products


def parse_feed(source: str | Path) -> list[Product]:
    """Wczytuje feed z pliku lub napisu. Wykrywa format po zawartosci."""
    if isinstance(source, Path) or (
        isinstance(source, str) and len(source) < 512 and Path(source).exists()
    ):
        text = Path(source).read_text(encoding="utf-8")
    else:
        text = source
    stripped = text.lstrip()
    if stripped.startswith("<"):
        return parse_xml(text)
    return parse_csv(text)
