from src.parse_feed import parse_feed, parse_xml, parse_csv, Product

XML = """<?xml version="1.0"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">
<channel>
<item>
  <g:id>A1</g:id>
  <g:title>Samsung Galaxy S24</g:title>
  <g:price>3499.00 PLN</g:price>
  <g:gtin>8806095299747</g:gtin>
  <g:brand>Samsung</g:brand>
  <g:availability>in_stock</g:availability>
  <g:custom_label_0>promo</g:custom_label_0>
</item>
</channel></rss>"""

CSV = "id,title,g:price,brand,availability\nB1,Sony sluchawki,199 PLN,Sony,in stock\n"

CSV_SEMICOLON = "id;title;price;brand\nC1;Produkt testowy;10 PLN;Marka\n"


def test_parse_xml_maps_namespaced_fields():
    prods = parse_xml(XML)
    assert len(prods) == 1
    p = prods[0]
    assert p.id == "A1"
    assert p.title == "Samsung Galaxy S24"
    assert p.price == "3499.00 PLN"
    assert p.brand == "Samsung"
    # nieznane pole trafia do extra, nie gubi sie
    assert p.extra.get("custom_label_0") == "promo"


def test_parse_csv_strips_g_prefix():
    prods = parse_csv(CSV)
    assert len(prods) == 1
    assert prods[0].price == "199 PLN"
    assert prods[0].brand == "Sony"


def test_parse_csv_semicolon_delimiter():
    prods = parse_csv(CSV_SEMICOLON)
    assert len(prods) == 1
    assert prods[0].id == "C1"
    assert prods[0].title == "Produkt testowy"


def test_parse_feed_autodetects_format():
    assert parse_feed(XML)[0].id == "A1"
    assert parse_feed(CSV)[0].id == "B1"


def test_product_as_dict_has_all_fields():
    p = Product(id="X", title="t")
    d = p.as_dict()
    assert "extra" not in d
    assert d["id"] == "X"
