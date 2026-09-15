#!/usr/bin/env python3
"""Demo: parse -> audit -> report -> fix na wbudowanym przykladowym feedzie.

Uzycie:
    python run.py                      # demo na data/sample_feed.xml
    python run.py sciezka/lub/URL      # wlasny feed (plik lub URL http/https)
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

from src.audit import audit_feed, at_risk
from src.fix import fix_feed, write_csv as fix_csv, write_xml, write_log_csv
from src.parse_feed import parse_feed
from src.report import summarize, write_csv as report_csv, write_html

ROOT = Path(__file__).parent
OUT = ROOT / "out"
DEFAULT_FEED = ROOT / "data" / "sample_feed.xml"


def load_source(arg: str | None) -> tuple[str, str]:
    """Zwraca (tekst_feedu, nazwa)."""
    if not arg:
        return DEFAULT_FEED.read_text(encoding="utf-8"), DEFAULT_FEED.name
    if arg.startswith(("http://", "https://")):
        with urllib.request.urlopen(arg, timeout=30) as r:  # noqa: S310
            return r.read().decode("utf-8", errors="replace"), arg
    p = Path(arg)
    return p.read_text(encoding="utf-8"), p.name


def main() -> int:
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    text, name = load_source(arg)
    OUT.mkdir(exist_ok=True)

    products = parse_feed(text)
    issues = audit_feed(products)
    summary = summarize(issues)
    risk = at_risk(issues)

    print("=" * 60)
    print(f"AUDYT FEEDU: {name}")
    print("=" * 60)
    print(f"Produktow w feedzie:        {summary['total']}")
    print(
        f"Zagrozonych odrzuceniem:    {summary['at_risk']} "
        f"({summary['at_risk'] / summary['total'] * 100:.0f}%)"
    )
    print(
        f"Bledy / ostrzezenia / info: "
        f"{summary['by_severity'].get('error', 0)} / "
        f"{summary['by_severity'].get('warning', 0)} / "
        f"{summary['by_severity'].get('info', 0)}"
    )
    print("\nProblemy wg typu (kod: liczba):")
    for code, cnt in summary["by_code"].items():
        ex = ", ".join(summary["examples"].get(code, []))
        print(f"  {code:<24} {cnt:>3}   przyklady: {ex}")

    html_path = write_html(issues, OUT / "raport.html", feed_name=name)
    csv_path = report_csv(issues, OUT / "raport.csv")

    fixed, log = fix_feed(products)
    fixed_csv = fix_csv(fixed, OUT / "feed_fixed.csv")
    fixed_xml = write_xml(fixed, OUT / "feed_fixed.xml")
    log_path = write_log_csv(log, OUT / "fix_log.csv")

    # ponowny audyt po naprawie
    issues_after = audit_feed(fixed)
    risk_after = at_risk(issues_after)

    print(f"\nAuto-fix: zastosowano {len(log)} poprawek.")
    print(f"Zagrozonych PRZED: {len(risk)}  ->  PO auto-fix: {len(risk_after)}")
    print("\nPliki wyjsciowe:")
    for pth in (html_path, csv_path, fixed_csv, fixed_xml, log_path):
        print(f"  {pth}")
    print("\nFluxLab - https://fluxlab.pl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
