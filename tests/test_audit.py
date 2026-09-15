from src.audit import audit_product, _valid_gtin, _parse_price
from src.parse_feed import Product


def codes(issues):
    return {i.code for i in issues}


def good_product(**kw):
    base = dict(
        id="P1",
        title="Samsung Galaxy S24 128GB czarny smartfon",
        description="Flagowy smartfon z ekranem AMOLED i dobrym aparatem 50 Mpix.",
        price="3499.00 PLN",
        gtin="8806095299747",
        brand="Samsung",
        condition="new",
        availability="in_stock",
        image_link="https://x.pl/a.jpg",
        google_product_category="267",
        link="https://x.pl/p",
    )
    base.update(kw)
    return Product(**base)


def test_clean_product_has_no_errors():
    issues = audit_product(good_product())
    assert not [i for i in issues if i.severity == "error"]


def test_valid_gtin_checksum():
    assert _valid_gtin("8806095299747")
    assert not _valid_gtin("1234567890123")  # zla cyfra kontrolna
    assert not _valid_gtin("123")  # zla dlugosc
    assert not _valid_gtin("abcdefgh")


def test_invalid_gtin_flagged():
    assert "invalid_gtin" in codes(audit_product(good_product(gtin="0000000000000")))


def test_missing_brand_and_gtin():
    c = codes(audit_product(good_product(brand="", gtin="")))
    assert "missing_brand" in c
    assert "missing_gtin" in c


def test_zero_price_is_error():
    issues = audit_product(good_product(price="0.00 PLN"))
    zero = [i for i in issues if i.code == "zero_price"]
    assert zero and zero[0].severity == "error"


def test_unparseable_price():
    assert "invalid_price" in codes(audit_product(good_product(price="widelki")))


def test_parse_price_variants():
    assert _parse_price("199.00 PLN") == 199.0
    assert _parse_price("49,90 zl") == 49.90
    assert _parse_price("") is None
    assert _parse_price("brak") is None


def test_title_too_short_and_long():
    assert "title_too_short" in codes(audit_product(good_product(title="Sony")))
    assert "title_too_long" in codes(audit_product(good_product(title="x" * 200)))


def test_bad_image_and_link_url():
    c = codes(audit_product(good_product(image_link="x.pl/a.jpg", link="ftp://x.pl")))
    assert "invalid_image" in c
    assert "invalid_link" in c


def test_invalid_availability_and_condition():
    c = codes(audit_product(good_product(availability="dostepny", condition="uzywany")))
    assert "invalid_availability" in c
    assert "invalid_condition" in c


def test_missing_image_is_error():
    issues = audit_product(good_product(image_link=""))
    err = [i for i in issues if i.code == "missing_image"]
    assert err and err[0].severity == "error"
