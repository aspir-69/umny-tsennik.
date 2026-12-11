"""Расчёты стоимости товаров в сопоставимых единицах."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    name: str
    price: float
    amount: float
    unit: str

    def normalized_price(self) -> float:
        factor = 1000 if self.unit.lower() in ("г", "грамм", "грамма", "граммов", "мл", "миллилитр", "миллилитра") else 1
        return self.price / (self.amount / factor)


def unit_label(unit: str) -> str:
    return "кг" if unit.lower() in ("г", "грамм", "грамма", "граммов", "кг", "килограмм") else "л"


def parse_product(text: str) -> Product:
    """Формат: название; цена в рублях; масса/объём; единица (г/кг/мл/л)."""
    parts = [part.strip() for part in text.split(";")]
    if len(parts) != 4:
        raise ValueError("Нужно 4 поля через точку с запятой: название; цена; количество; единица (г/кг/мл/л).")
    name, raw_price, raw_amount, unit = parts
    try:
        price = float(raw_price.replace(",", "."))
        amount = float(raw_amount.replace(",", "."))
    except ValueError as exc:
        raise ValueError("Цена и количество должны быть числами. Например: Молоко; 89,90; 900; мл") from exc
    if not name or price <= 0 or amount <= 0:
        raise ValueError("Название должно быть заполнено, а цена и количество — больше нуля.")
    unit = unit.lower()
    if unit not in ("г", "кг", "мл", "л"):
        raise ValueError("Единица должна быть одной из: г, кг, мл, л.")
    if unit in ("г", "мл"):
        normalized = price * 1000 / amount
    else:
        normalized = price / amount
    if not (0 < normalized < 1_000_000):
        raise ValueError("Проверь цену и количество.")
    return Product(name=name, price=price, amount=amount, unit=unit)


def compare_products(first: Product, second: Product) -> dict:
    first_unit = unit_label(first.unit)
    second_unit = unit_label(second.unit)
    if first_unit != second_unit:
        raise ValueError("Нельзя напрямую сравнить массу и объём. Выбери товары в одинаковых единицах: оба в г/кг или оба в мл/л.")
    def per_base(product: Product) -> float:
        if product.unit in ("г", "мл"):
            return product.price * 1000 / product.amount
        return product.price / product.amount
    a, b = per_base(first), per_base(second)
    if abs(a - b) < 0.005:
        winner = "Стоимость одинаковая."
        saving = 0.0
    elif a < b:
        winner = f"Выгоднее «{first.name}»."
        saving = b - a
    else:
        winner = f"Выгоднее «{second.name}»."
        saving = a - b
    return {"first_unit_price": a, "second_unit_price": b, "unit": first_unit,
            "winner": winner, "difference": saving}


def discount_percent(old_price: float, new_price: float) -> float:
    if old_price <= 0 or new_price < 0:
        raise ValueError("Старая цена должна быть больше нуля, новая — неотрицательной.")
    return (old_price - new_price) / old_price * 100
