import re

# Приводит номер к виду +7XXXXXXXXXX
def normalize_phone(raw: str) -> str:
    if raw is None:
        raise ValueError("Телефон не указан")
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 11 and digits[0] == "8":
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    elif not (len(digits) == 11 and digits[0] == "7"):
        raise ValueError("Телефон должен содержать 10 цифр после +7")
    return "+" + digits