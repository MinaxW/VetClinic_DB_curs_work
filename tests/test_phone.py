import pytest

from app.services.phone_normalize import normalize_phone


def test_normalize_phone_accepts_formats():
    assert normalize_phone("+79991234567") == "+79991234567"
    assert normalize_phone("89991234567") == "+79991234567"
    assert normalize_phone("9991234567") == "+79991234567"
    assert normalize_phone("+7 999 123-45-67") == "+79991234567"
    assert normalize_phone("8 (999) 123 45 67") == "+79991234567"


def test_normalize_phone_rejects_invalid():
    with pytest.raises(ValueError):
        normalize_phone("123")
    with pytest.raises(ValueError):
        normalize_phone("")
    with pytest.raises(ValueError):
        normalize_phone(None)