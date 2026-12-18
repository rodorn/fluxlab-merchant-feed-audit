# merchant-feed-audit

Narzedzie do audytu i naprawy feedow produktowych dla Google Merchant Center oraz Meta Catalog. Wykrywa najczestsze przyczyny odrzucen produktow, generuje czytelny raport i automatycznie poprawia to, co da sie poprawic bezpiecznie.

Kierowane do malych sklepow, ktore trace zasieg reklamowy przez bledy w feedzie (brak GTIN, brak marki, zle ceny, niepoprawna dostepnosc).

## Co robi

1. **Parsowanie** feedu z dwoch formatow: Google Merchant XML (RSS 2.0, namespace `g:`) oraz CSV (autodetekcja separatora, prefiks `g:` opcjonalny). Wszystko normalizowane do wspolnego modelu: `id, title, description, price, gtin, brand, condition, availability, image_link, google_product_category, link`.
2. **Audyt** wg regul odzwierciedlajacych wymagania Google: walidacja GTIN cyfra kontrolna, brak marki, dlugosc tytulu, kategoria, poprawnosc URL zdjecia i strony, cena zero lub brak, dozwolone wartosci `availability` i `condition`, dlugosc opisu. Kazdy problem ma wage: `error`, `warning`, `info`.
3. **Raport** HTML i CSV: podsumowanie ile produktow jest zagrozonych odrzuceniem, tabela problem, liczba, przyklady, rekomendacje napraw.
4. **Auto-fix**: dopisanie marki z tytulu, mapowanie `availability` i `condition` na wartosci Google, przyciecie zbyt dlugiego tytulu. Zapisuje poprawiony feed jako CSV i XML plus log zmian.

## Wymagania

Python 3.12+ (dziala tez na nowszych). Jedyna zaleznosc to `pytest` (do testow). Sam tool korzysta wylacznie z biblioteki standardowej.

## Uruchomienie

```bash
pip install -r requirements.txt

# demo na wbudowanym przykladowym feedzie (kilkanascie produktow, czesc z bledami)
python run.py
```

Wyniki trafiaja do katalogu `out/`:

- `raport.html` i `raport.csv` - audyt
- `feed_fixed.csv` i `feed_fixed.xml` - poprawiony feed
- `fix_log.csv` - lista zastosowanych zmian

## Wlasny feed

Z pliku lokalnego:

```bash
python run.py sciezka/do/feed.xml
python run.py sciezka/do/feed.csv
```

Bezposrednio z adresu URL (np. link do feedu z platformy sklepowej):

```bash
python run.py https://twojsklep.pl/feed/google.xml
```

Narzedzie pobierze feed, przeprowadzi audyt i wygeneruje raport oraz poprawiona wersje.

## Uzycie jako biblioteka

```python
from src.parse_feed import parse_feed
from src.audit import audit_feed, at_risk
from src.report import summarize, write_html
from src.fix import fix_feed, write_csv

products = parse_feed("feed.xml")
issues = audit_feed(products)
print(summarize(issues))
write_html(issues, "raport.html", feed_name="feed.xml")

fixed, log = fix_feed(products)
write_csv(fixed, "feed_fixed.csv")
```

## Testy

```bash
pytest -q
```

CI (GitHub Actions, `.github/workflows/ci.yml`) uruchamia testy na Pythonie 3.12 oraz smoke test dema przy kazdym pushu i pull requeście.

## Struktura

```
src/parse_feed.py   parsowanie XML i CSV, model produktu
src/audit.py        reguly wykrywania problemow
src/report.py       raport HTML i CSV
src/fix.py          auto-poprawki i zapis feedu
run.py              demo end to end
data/               przykladowe feedy
tests/              testy pytest
```

## Zakres i ograniczenia

Reguly odzwierciedlaja najczestsze przyczyny odrzucen, nie zastepuja pelnej specyfikacji Google. Kategorie produktowe sprawdzane sa strukturalnie (ID lub sciezka), bez porownania z pelna taksonomia. Auto-fix stosuje tylko zmiany bezpieczne i wszystkie loguje do weryfikacji.

---

Wersja online: https://fluxlab.pl/audyt-sklepu. Zbudowane przez FluxLab, https://fluxlab.pl. Automatyzacja procesow i wdrozenia AI dla malych firm.
