"""Reguly wykrywania typowych przyczyn odrzucen feedu produktowego."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .parse_feed import Product

# Dozwolone wartosci wg specyfikacji Google Merchant.
VALID_CONDITION = {"new", "refurbished", "used"}
VALID_AVAILABILITY = {"in_stock", "out_of_stock", "preorder", "backorder"}

TITLE_MIN = 15
TITLE_MAX = 150
DESC_MIN = 30

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@dataclass
class Issue:
    product_id: str
    field: str
    code: str
    severity: str  # error | warning | info
    message: str


def _valid_gtin(gtin: str) -> bool:
    """Walidacja GTIN-8/12/13/14 przez cyfre kontrolna (algorytm Luhn mod 10)."""
    digits = gtin.strip()
    if not digits.isdigit() or len(digits) not in (8, 12, 13, 14):
        return False
    if set(digits) == {"0"}:  # placeholder z samych zer
        return False
    nums = [int(c) for c in digits]
    check = nums[-1]
    body = nums[:-1][::-1]
    total = 0
    for i, d in enumerate(body):
        total += d * (3 if i % 2 == 0 else 1)
    calc = (10 - (total % 10)) % 10
    return calc == check


def _parse_price(price: str) -> float | None:
    """Wyciaga wartosc liczbowa z ceny typu '199.00 PLN'."""
    if not price:
        return None
    m = re.search(r"[-+]?\d+(?:[.,]\d+)?", price)
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "."))
    except ValueError:
        return None


def audit_product(p: Product) -> list[Issue]:
    pid = p.id or "(brak id)"
    issues: list[Issue] = []

    def add(field, code, sev, msg):
        issues.append(Issue(pid, field, code, sev, msg))

    if not p.id:
        add("id", "missing_id", "error", "Brak identyfikatora produktu (id)")

    # GTIN
    if not p.gtin:
        add(
            "gtin",
            "missing_gtin",
            "warning",
            "Brak GTIN. Google moze ograniczyc zasieg produktow markowych",
        )
    elif not _valid_gtin(p.gtin):
        add(
            "gtin",
            "invalid_gtin",
            "error",
            f"Niepoprawny GTIN '{p.gtin}' (bledna cyfra kontrolna lub dlugosc)",
        )

    # brand
    if not p.brand:
        add(
            "brand",
            "missing_brand",
            "warning",
            "Brak marki (brand). Wymagana dla wiekszosci kategorii",
        )

    # title
    tlen = len(p.title)
    if not p.title:
        add("title", "missing_title", "error", "Brak tytulu produktu")
    elif tlen < TITLE_MIN:
        add(
            "title",
            "title_too_short",
            "warning",
            f"Tytul za krotki ({tlen} zn., zalecane >= {TITLE_MIN})",
        )
    elif tlen > TITLE_MAX:
        add(
            "title",
            "title_too_long",
            "warning",
            f"Tytul za dlugi ({tlen} zn., limit {TITLE_MAX}, zostanie uciety)",
        )

    # google_product_category
    if not p.google_product_category:
        add(
            "google_product_category",
            "missing_category",
            "warning",
            "Brak google_product_category. Utrudnia klasyfikacje",
        )
    elif not (p.google_product_category.isdigit() or ">" in p.google_product_category):
        add(
            "google_product_category",
            "invalid_category",
            "info",
            "Kategoria nie jest ID ani sciezka '>' - zweryfikuj z taksonomia Google",
        )

    # image_link
    if not p.image_link:
        add("image_link", "missing_image", "error", "Brak image_link")
    elif not re.match(r"^https?://", p.image_link, re.I):
        add(
            "image_link",
            "invalid_image",
            "error",
            f"image_link nie jest poprawnym URL: '{p.image_link}'",
        )

    # price
    price_val = _parse_price(p.price)
    if not p.price:
        add("price", "missing_price", "error", "Brak ceny")
    elif price_val is None:
        add("price", "invalid_price", "error", f"Nie mozna odczytac ceny: '{p.price}'")
    elif price_val <= 0:
        add("price", "zero_price", "error", f"Cena <= 0: '{p.price}'")

    # availability
    if not p.availability:
        add("availability", "missing_availability", "warning", "Brak availability")
    elif p.availability.strip().lower() not in VALID_AVAILABILITY:
        add(
            "availability",
            "invalid_availability",
            "warning",
            f"Niepoprawne availability '{p.availability}' "
            f"(dozwolone: {', '.join(sorted(VALID_AVAILABILITY))})",
        )

    # condition
    if p.condition and p.condition.strip().lower() not in VALID_CONDITION:
        add(
            "condition",
            "invalid_condition",
            "warning",
            f"Niepoprawne condition '{p.condition}' "
            f"(dozwolone: {', '.join(sorted(VALID_CONDITION))})",
        )

    # description
    dlen = len(p.description)
    if not p.description:
        add("description", "missing_description", "warning", "Brak opisu")
    elif dlen < DESC_MIN:
        add(
            "description",
            "description_too_short",
            "info",
            f"Opis za krotki ({dlen} zn., zalecane >= {DESC_MIN})",
        )

    # link
    if not p.link:
        add("link", "missing_link", "error", "Brak link (URL strony produktu)")
    elif not re.match(r"^https?://", p.link, re.I):
        add("link", "invalid_link", "error", f"link nie jest poprawnym URL: '{p.link}'")

    return issues


def audit_feed(products: list[Product]) -> dict[str, list[Issue]]:
    """Zwraca mape id_produktu -> lista problemow."""
    result: dict[str, list[Issue]] = {}
    for p in products:
        result[p.id or f"(brak id #{len(result)})"] = audit_product(p)
    return result


def at_risk(issues_by_product: dict[str, list[Issue]]) -> set[str]:
    """Produkty zagrozone odrzuceniem (maja co najmniej jeden error)."""
    return {
        pid
        for pid, iss in issues_by_product.items()
        if any(i.severity == "error" for i in iss)
    }
