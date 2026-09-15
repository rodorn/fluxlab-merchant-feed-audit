"""Generowanie raportu z audytu feedu: HTML + CSV."""

from __future__ import annotations

import csv
import html
from collections import Counter, defaultdict
from pathlib import Path

from .audit import Issue, at_risk

# Rekomendacje napraw per kod problemu.
RECOMMENDATIONS = {
    "missing_id": "Nadaj kazdemu produktowi unikalny, staly identyfikator.",
    "missing_gtin": "Uzupelnij GTIN (EAN/UPC) od producenta. Krytyczne dla produktow markowych.",
    "invalid_gtin": "Popraw GTIN. Sprawdz dlugosc (8/12/13/14 cyfr) i cyfre kontrolna.",
    "missing_brand": "Dodaj marke. Mozna czesciowo wyprowadzic z tytulu (auto-fix).",
    "missing_title": "Uzupelnij tytul produktu.",
    "title_too_short": "Rozbuduj tytul: marka + model + kluczowe cechy.",
    "title_too_long": "Skroc tytul do 150 znakow, najwazniejsze na poczatku.",
    "missing_category": "Przypisz google_product_category z taksonomii Google.",
    "invalid_category": "Uzyj ID kategorii lub pelnej sciezki 'A > B > C'.",
    "missing_image": "Dodaj image_link do zdjecia glownego (HTTPS).",
    "invalid_image": "Popraw URL zdjecia (musi zaczynac sie od http/https).",
    "missing_price": "Uzupelnij cene z waluta, np. '199.00 PLN'.",
    "invalid_price": "Podaj cene w formacie liczbowym z waluta.",
    "zero_price": "Cena musi byc wieksza od zera.",
    "missing_availability": "Ustaw availability (in_stock/out_of_stock/preorder/backorder).",
    "invalid_availability": "Zmapuj dostepnosc na dozwolone wartosci (auto-fix).",
    "invalid_condition": "Ustaw condition na new/refurbished/used.",
    "missing_description": "Dodaj opis produktu (min. 30 znakow).",
    "description_too_short": "Rozbuduj opis: cechy, zastosowanie, korzysci.",
    "missing_link": "Dodaj link do strony produktu (HTTPS).",
    "invalid_link": "Popraw URL strony produktu.",
}

SEV_LABEL = {"error": "Blad", "warning": "Ostrzezenie", "info": "Info"}


def summarize(issues_by_product: dict[str, list[Issue]]) -> dict:
    total = len(issues_by_product)
    risk = at_risk(issues_by_product)
    code_counter: Counter = Counter()
    examples: dict[str, list[str]] = defaultdict(list)
    sev_counter: Counter = Counter()
    for pid, issues in issues_by_product.items():
        for i in issues:
            code_counter[i.code] += 1
            sev_counter[i.severity] += 1
            if len(examples[i.code]) < 3 and pid not in examples[i.code]:
                examples[i.code].append(pid)
    return {
        "total": total,
        "at_risk": len(risk),
        "at_risk_ids": sorted(risk),
        "by_code": dict(code_counter.most_common()),
        "by_severity": dict(sev_counter),
        "examples": {k: v for k, v in examples.items()},
    }


def write_csv(issues_by_product: dict[str, list[Issue]], path: str | Path) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "field", "code", "severity", "message"])
        for issues in issues_by_product.values():
            for i in issues:
                w.writerow([i.product_id, i.field, i.code, i.severity, i.message])
    return path


def _sev_meta(code_severity: dict[str, str], code: str) -> str:
    return code_severity.get(code, "info")


def write_html(
    issues_by_product: dict[str, list[Issue]], path: str | Path, feed_name: str = "feed"
) -> Path:
    path = Path(path)
    s = summarize(issues_by_product)
    code_severity: dict[str, str] = {}
    for issues in issues_by_product.values():
        for i in issues:
            code_severity[i.code] = i.severity

    esc = html.escape
    rows = []
    for code, count in s["by_code"].items():
        sev = _sev_meta(code_severity, code)
        ex = ", ".join(esc(x) for x in s["examples"].get(code, []))
        rec = esc(RECOMMENDATIONS.get(code, ""))
        rows.append(
            f'<tr class="{sev}"><td>{esc(SEV_LABEL.get(sev, sev))}</td>'
            f"<td>{esc(code)}</td><td class='num'>{count}</td>"
            f"<td>{ex}</td><td>{rec}</td></tr>"
        )
    rows_html = "\n".join(rows) or '<tr><td colspan="5">Brak problemow.</td></tr>'

    pct = (s["at_risk"] / s["total"] * 100) if s["total"] else 0
    doc = f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Audyt feedu - {esc(feed_name)}</title>
<style>
 body{{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f6f7f9;color:#1c2430}}
 .wrap{{max-width:960px;margin:0 auto;padding:24px}}
 h1{{font-size:22px}}
 .kpi{{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0}}
 .card{{background:#fff;border-radius:10px;padding:16px 20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
 .card .big{{font-size:30px;font-weight:700}}
 .risk .big{{color:#c0392b}}
 table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
 th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid #eef0f3;font-size:14px;vertical-align:top}}
 th{{background:#101828;color:#fff}}
 td.num{{text-align:right;font-variant-numeric:tabular-nums}}
 tr.error td:first-child{{color:#c0392b;font-weight:600}}
 tr.warning td:first-child{{color:#b9770e;font-weight:600}}
 tr.info td:first-child{{color:#2c6fbb;font-weight:600}}
 footer{{margin-top:28px;font-size:13px;color:#667085;text-align:center}}
 a{{color:#2c6fbb}}
</style></head><body><div class="wrap">
<h1>Audyt feedu produktowego</h1>
<p>Feed: <b>{esc(feed_name)}</b></p>
<div class="kpi">
 <div class="card"><div>Produktow</div><div class="big">{s["total"]}</div></div>
 <div class="card risk"><div>Zagrozonych odrzuceniem</div>
   <div class="big">{s["at_risk"]}</div><div>{pct:.0f}% feedu</div></div>
 <div class="card"><div>Bledow / ostrzezen</div>
   <div class="big">{s["by_severity"].get("error", 0)} / {s["by_severity"].get("warning", 0)}</div></div>
</div>
<h2>Problemy wg typu</h2>
<table><thead><tr><th>Waga</th><th>Kod</th><th>Liczba</th>
 <th>Przyklady (id)</th><th>Rekomendacja naprawy</th></tr></thead>
<tbody>
{rows_html}
</tbody></table>
<footer>Wygenerowano przez merchant-feed-audit &middot;
 <a href="https://fluxlab.pl">FluxLab &mdash; https://fluxlab.pl</a></footer>
</div></body></html>"""
    path.write_text(doc, encoding="utf-8")
    return path
