import pytest

from app.services.auth_service import (
    hash_password, verify_password, authenticate,
)
from app.models.auth import User, Role


def test_hash_and_verify():
    h = hash_password("secret123")
    assert h.startswith("$2b$")
    assert verify_password("secret123", h)
    assert not verify_password("wrong", h)


def test_authenticate_success_and_failure(session):
    # Создаём тестового пользователя
    role = session.query(Role).filter(Role.name == "admin").first()
    assert role is not None

    user = User(
        login="_test_login_1",
        password_hash=hash_password("testpass"),
        is_active=True,
        role=role,
    )
    session.add(user)
    session.flush()

    # Успешная аутентификация
    ok_user, error = authenticate(session, "_test_login_1", "testpass")
    assert ok_user is not None
    assert error is None

    # Неверный пароль
    bad_user, error = authenticate(session, "_test_login_1", "wrong")
    assert bad_user is None
    assert error is not None

    # Несуществующий логин
    no_user, error = authenticate(session, "_nonexistent_", "x")
    assert no_user is None

    # Заблокированный пользователь
    user.is_active = False
    session.flush()
    blocked, error = authenticate(session, "_test_login_1", "testpass")
    assert blocked is None
    assert error is not None and "блок" in error.lower()