from __future__ import annotations

import re
from tkinter import messagebox

from sqlalchemy.orm import selectinload

from app.core.db import Session
from app.models.enums import VetStatus, AppointmentStatus
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.vet import Specialization, Vet
from app.services.permissions import ADMIN_ONLY
from app.services.phone_normalize import normalize_phone
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, Filter, ListWindow, QueryState

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value) -> str | None:
    if value is None or value == "":
        return None
    if not EMAIL_RE.match(value):
        return "Некорректный email"
    return None


def _status_values():
    return [(s.value, s.value) for s in VetStatus]


def _fetch(state: QueryState) -> tuple[list[Vet], int]:
    with Session() as session:
        q = session.query(Vet)
        if state.search:
            q = q.filter(Vet.full_name.ilike(f"%{state.search}%"))
        status = state.filters.get("status")
        if status is not None:
            q = q.filter(Vet.status == status)
        total = q.count()

        sort_map = {"id": Vet.id, "full_name": Vet.full_name,
                    "phone": Vet.phone, "email": Vet.email}
        col = sort_map.get(state.sort_key or "id", Vet.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = (q.options(selectinload(Vet.specializations))
                .offset(state.offset).limit(state.limit).all())
        return rows, total


class VetForm(FormDialog):
    def __init__(self, master, vet: Vet | None = None, on_saved=None):
        self._vet = vet
        self._on_saved = on_saved

        # Загрузка специализаций
        try:
            with Session() as session:
                spec_rows = session.query(Specialization).order_by(Specialization.name).all()
                self._spec_values = [(s.name, s.id) for s in spec_rows]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить специализации:\n{e}",
                                 parent=master)
            self._spec_values = []

        initial = {}
        if vet is not None:
            initial = {
                "full_name": vet.full_name,
                "phone": vet.phone,
                "email": vet.email,
                "status": vet.status,
                "specializations": [s.id for s in vet.specializations],
            }
        else:
            initial = {"status": VetStatus.WORKING.value}

        super().__init__(
            master,
            title="Ветеринар — редактирование записи" if vet else "Ветеринар — создание записи",
            fields=[
                FieldDef("full_name", "ФИО", required=True, width=40),
                FieldDef("phone", "Телефон", required=True, width=25),
                FieldDef("email", "Email", required=True, width=30,
                         validator=_validate_email),
                FieldDef("status", "Статус", kind="combobox", required=True,
                         values=_status_values(), width=20),
                FieldDef("specializations", "Специализации", kind="listbox",
                         required=True, width=40, multiple=True, height=6,
                         values=self._spec_values),
            ],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        phone = normalize_phone(values["phone"])
        spec_ids: list[int] = values["specializations"]

        # Проверка: нельзя уволить ветеринара с запланированными записями
        new_status = values["status"]
        if self._vet is not None and new_status == VetStatus.FIRED.value:
            with Session() as session:
                scheduled = session.query(Appointment).filter(
                    Appointment.vet_id == self._vet.id,
                    Appointment.status == AppointmentStatus.SCHEDULED.value,
                ).count()
            if scheduled > 0:
                raise ValueError(
                    f"Нельзя уволить ветеринара «{self._vet.full_name}»: "
                    f"у него {scheduled} запланированных записей. "
                    f"Сначала отмените или переназначьте их."
                )

        with Session() as session, session.begin():
            # Загружаем специализации один раз
            specs = (session.query(Specialization)
                     .filter(Specialization.id.in_(spec_ids)).all())
            if len(specs) != len(spec_ids):
                raise ValueError("Некоторые специализации не найдены")

            if self._vet is None:
                vet = Vet(
                    full_name=values["full_name"],
                    phone=phone,
                    email=values["email"],
                    status=values["status"],
                )
                vet.specializations = specs
                session.add(vet)
            else:
                v = session.get(Vet, self._vet.id)
                if v is None:
                    raise ValueError("Ветеринар не найден")
                v.full_name = values["full_name"]
                v.phone = phone
                v.email = values["email"]
                v.status = values["status"]
                v.specializations = specs   # SQLAlchemy сама обновит vet_specialization
        if self._on_saved:
            self._on_saved()


def show_vets(master) -> ListWindow:
    def on_add(_selected):
        VetForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        VetForm(master, vet=selected[0],
                on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        vet = selected[0]
        with Session() as session:
            appt_count = session.query(Appointment).filter(
                Appointment.vet_id == vet.id).count()
            visit_count = session.query(Visit).filter(
                Visit.vet_id == vet.id).count()
        if appt_count > 0 or visit_count > 0:
            raise ValueError(
                f"Нельзя удалить ветеринара «{vet.full_name}»: "
                f"у него {appt_count} записей и {visit_count} приёмов."
            )
        with Session() as session, session.begin():
            v = session.get(Vet, vet.id)
            if v is not None:
                session.delete(v)

    def getter_specs(v: Vet) -> str:
        return ", ".join(s.name for s in v.specializations) or "—"

    win = ListWindow(
        master,
        title="Ветеринары",
        columns=[
            Column("id", "ID", getter=lambda v: str(v.id), width=50),
            Column("full_name", "ФИО", getter=lambda v: v.full_name, width=200),
            Column("phone", "Телефон", getter=lambda v: v.phone, width=150),
            Column("email", "Email", getter=lambda v: v.email, width=200),
            Column("status", "Статус", getter=lambda v: v.status, width=120),
            Column("specializations", "Специализации",
                   getter=getter_specs, width=250, sortable=False),
        ],
        fetch_page=_fetch,
        filters=[Filter("status", "Статус",
                        values=[("(все)", None)] + _status_values(), width=20)],
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить ветеринара? Действие необратимо."),
        ],
    )
    return win