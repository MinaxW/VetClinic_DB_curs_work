from __future__ import annotations

import re

from app.core.db import Session
from app.models.owner import Owner
from app.services.phone_normalize import normalize_phone
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value) -> str | None:
    if value is None or value == "":
        return None
    if not EMAIL_RE.match(value):
        return "Некорректный email"
    return None


class OwnerForm(FormDialog):
    def __init__(self, master, owner: Owner | None = None,
                 on_saved=None):
        self._owner = owner
        self._on_saved = on_saved

        initial = {}
        if owner is not None:
            initial = {
                "full_name": owner.full_name,
                "phone": owner.phone,
                "email": owner.email or "",
                "address": owner.address or "",
            }

        super().__init__(
            master,
            title="Хозяин — редактирование записи" if owner else "Хозяин — создание записи",
            fields=[
                FieldDef("full_name", "ФИО", required=True, width=40),
                FieldDef("phone", "Телефон", required=True, width=25),
                FieldDef("email", "Email", width=30,
                         validator=_validate_email),
                FieldDef("address", "Адрес", width=40),
            ],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        phone = normalize_phone(values["phone"])

        with Session() as session, session.begin():
            if self._owner is None:
                session.add(Owner(
                    full_name=values["full_name"],
                    phone=phone,
                    email=values["email"],
                    address=values["address"],
                ))
            else:
                o = session.get(Owner, self._owner.id)
                if o is None:
                    raise ValueError("Хозяин не найден")
                o.full_name = values["full_name"]
                o.phone = phone
                o.email = values["email"]
                o.address = values["address"]

        if self._on_saved:
            self._on_saved()