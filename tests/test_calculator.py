import pytest
from calculator import parse_product, compare_products, discount_percent


def test_parse_product_and_compare():
    a = parse_product("Молоко А; 89,90; 900; мл")
    b = parse_product("Молоко Б; 99; 1000; мл")
    result = compare_products(a, b)
    assert result["first_unit_price"] == pytest.approx(99.8888889)
    assert result["second_unit_price"] == pytest.approx(99.0)
    assert result["winner"] == "Выгоднее «Молоко Б»."


def test_grams_to_kilograms():
    a = parse_product("Рис; 120; 800; г")
    b = parse_product("Рис; 145; 1; кг")
    result = compare_products(a, b)
    assert result["first_unit_price"] == pytest.approx(150)
    assert result["second_unit_price"] == pytest.approx(145)


def test_reject_mass_vs_volume():
    a = parse_product("Молоко; 90; 900; мл")
    b = parse_product("Сахар; 80; 1; кг")
    with pytest.raises(ValueError):
        compare_products(a, b)


def test_discount():
    assert discount_percent(150, 120) == pytest.approx(20)


def test_invalid_product():
    with pytest.raises(ValueError):
        parse_product("Молоко; -10; 900; мл")
