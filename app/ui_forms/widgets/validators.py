from decimal import Decimal, InvalidOperation

# Парсит строку в Decimal. Принимает ',' и '.' как разделитель
def parse_decimal(raw: str) -> Decimal:
    if raw is None:
        raise ValueError("Значение не задано")
    s = str(raw).strip().replace(",", ".")
    if not s:
        raise ValueError("Значение не задано")
    try:
        return Decimal(s)
    except InvalidOperation:
        raise ValueError(f"«{raw}» — не число")


def validate_price(raw) -> str | None:
    if raw is None or str(raw).strip() == "":
        return "Укажите цену"
    try:
        d = parse_decimal(raw)
    except ValueError as e:
        return str(e)
    if d < 0:
        return "Цена не может быть отрицательной"
    if d.as_tuple().exponent < -2:
        return "Не более 2 знаков после запятой"
    return None