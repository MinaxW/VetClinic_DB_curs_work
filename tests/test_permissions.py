import pytest

from app.core.user_session_state import current_user
from app.services.permissions import has_role, ADMIN_ONLY, ADMIN_AND_REGISTRAR
from app.models.enums import RoleName


def test_has_role(monkeypatch):
    monkeypatch.setattr(current_user, "role_name", RoleName.ADMIN.value)
    assert has_role(RoleName.ADMIN.value)
    assert has_role(*ADMIN_ONLY)
    assert has_role(*ADMIN_AND_REGISTRAR)
    assert not has_role(RoleName.VET.value)

    monkeypatch.setattr(current_user, "role_name", RoleName.REGISTRAR.value)
    assert not has_role(*ADMIN_ONLY)
    assert has_role(*ADMIN_AND_REGISTRAR)

    monkeypatch.setattr(current_user, "role_name", RoleName.VET.value)
    assert not has_role(*ADMIN_AND_REGISTRAR)