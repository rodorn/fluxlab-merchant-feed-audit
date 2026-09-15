from src.fix import fix_product, fix_feed, write_csv, write_xml
from src.parse_feed import Product, parse_feed


def test_brand_from_title():
    p = Product(id="1", title="Samsung Galaxy S24 czarny", brand="")
    fixed, log = fix_product(p)
    assert fixed.brand == "Samsung"
    assert any(e.field == "brand" for e in log)


def test_availability_mapping():
    p = Product(id="1", availability="dostepny")
    fixed, _ = fix_product(p)
    assert fixed.availability == "in_stock"

    p2 = Product(id="2", availability="out of stock")
    assert fix_product(p2)[0].availability == "out_of_stock"


def test_missing_availability_defaults_in_stock():
    fixed, log = fix_product(Product(id="1", availability=""))
    assert fixed.availability == "in_stock"
    assert any(e.field == "availability" for e in log)


def test_condition_mapping():
    fixed, _ = fix_product(Product(id="1", condition="uzywany"))
    assert fixed.condition == "used"


def test_title_trimmed_to_limit():
    long_title = "x" * 200
    fixed, log = fix_product(Product(id="1", title=long_title))
    assert len(fixed.title) <= 150
    assert any(e.field == "title" for e in log)


def test_fix_does_not_mutate_original():
    p = Product(id="1", availability="dostepny")
    fix_product(p)
    assert p.availability == "dostepny"


def test_write_csv_and_xml_roundtrip(tmp_path):
    products = [
        Product(
            id="1",
            title="Sony sluchawki",
            price="199 PLN",
            gtin="4548736132009",
            brand="Sony",
            availability="in_stock",
            image_link="https://x.pl/a.jpg",
            link="https://x.pl/p",
        ),
    ]
    csv_path = write_csv(products, tmp_path / "f.csv")
    xml_path = write_xml(products, tmp_path / "f.xml")

    from_csv = parse_feed(csv_path.read_text())
    from_xml = parse_feed(xml_path.read_text())
    assert from_csv[0].id == "1"
    assert from_xml[0].brand == "Sony"
    assert from_xml[0].price == "199 PLN"


def test_fix_feed_reduces_issues():
    products = [
        Product(id="1", title="Samsung TV", availability="dostepny", brand=""),
        Product(id="2", condition="nowy"),
    ]
    fixed, log = fix_feed(products)
    assert len(fixed) == 2
    assert log  # cos poprawiono
