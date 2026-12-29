import pytest

from app.services.import_service import (
    RowError, _validate_owner, _validate_pet,
)
from app.models.owner import Owner


def test_validate_owner_ok():
    row = {
        "телефон_хозяина": "+79991234567",
        "фио_хозяина": "Иванов Иван",
        "email_хозяина": "ivan@mail.ru",
        "адрес_хозяина": "Москва",
    }
    owner = _validate_owner(row, owner_cache={})
    assert owner.full_name == "Иванов Иван"
    assert owner.phone == "+79991234567"
    assert owner.email == "ivan@mail.ru"


def test_validate_owner_rejects_bad_phone():
    row = {
        "телефон_хозяина": "123",
        "фио_хозяина": "Иванов Иван",
        "email_хозяина": "",
        "адрес_хозяина": "",
    }
    with pytest.raises(RowError, match="Телефон"):
        _validate_owner(row, owner_cache={})


def test_validate_owner_rejects_bad_email():
    row = {
        "телефон_хозяина": "+79991234567",
        "фио_хозяина": "Иванов Иван",
        "email_хозяина": "not-an-email",
        "адрес_хозяина": "",
    }
    with pytest.raises(RowError, match="email"):
        _validate_owner(row, owner_cache={})


def test_validate_owner_rejects_name_mismatch_with_existing():
    existing = Owner(id=1, full_name="Иванов Иван", phone="+79991234567")
    row = {
        "телефон_хозяина": "+79991234567",
        "фио_хозяина": "Другое Имя",
        "email_хозяина": "",
        "адрес_хозяина": "",
    }
    with pytest.raises(RowError, match="не совпадает"):
        _validate_owner(row, owner_cache={"+79991234567": existing})


def test_validate_pet_ok(session):
    from app.models.pet import Species, Breed
    species_cache = {s.name: s for s in session.query(Species).all()}
    breed_cache = {(b.species_id, b.name): b for b in session.query(Breed).all()}

    row = {
        "кличка": "Барсик",
        "вид": "кошка",
        "порода": "",
        "пол": "М",
        "возраст": "3",
    }

    pet = _validate_pet(row,species_cache, breed_cache)

    assert pet["name"] == "Барсик"
    assert pet["species_id"] == 6
    assert pet["breed_id"] is None
    assert pet["gender"] == "М"
    assert pet["age"] == 3



def test_validate_pet_rejects_unknown_species(session):
    from app.models.pet import Species, Breed
    species_cache = {s.name: s for s in session.query(Species).all()}
    breed_cache = {(b.species_id, b.name): b for b in session.query(Breed).all()}

    row = {
        "кличка": "Барсик",
        "вид": "_несуществующий_вид_xyz",
        "порода": "",
        "пол": "М",
        "возраст": "3",
    }
    with pytest.raises(RowError, match="не найден"):
        _validate_pet(row, species_cache, breed_cache)


def test_validate_pet_rejects_bad_gender(session):
    from app.models.pet import Species, Breed
    species_cache = {s.name: s for s in session.query(Species).all()}
    breed_cache = {(b.species_id, b.name): b for b in session.query(Breed).all()}

    row = {
        "кличка": "Барсик",
        "вид": "кошка",
        "порода": "",
        "пол": "X",
        "возраст": "3",
    }
    with pytest.raises(RowError, match="пол"):
        _validate_pet(row, species_cache, breed_cache)