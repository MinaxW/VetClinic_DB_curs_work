from __future__ import annotations

from datetime import datetime
from tkinter import messagebox, ttk

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.core.user_session_state import current_user
from app.models.enums import AppointmentStatus, RoleName
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.pet import Pet
from app.models.vet import Vet
from app.models.sales import Receipt
from app.services.permissions import ADMIN_AND_REGISTRAR, ADMIN_ONLY, has_role
from app.ui_forms.appointment.form import AppointmentForm
from app.ui_forms.widgets.list_window import (
    Action, Column, Filter, ListWindow, QueryState,
)

DATETIME_FORMAT = "%Y-%m-%d %H:%M"

def _fetch(state: QueryState) -> tuple[list[Appointment], int]:
    with Session() as session:
        q = session.query(Appointment).options(
            joinedload(Appointment.pet).joinedload(Pet.owner),
            joinedload(Appointment.vet),
        )

        # Ролевая фильтрация: ветеринар видит только свои записи
        if current_user.role_name == RoleName.VET.value:
            if current_user.vet_id is None:
                return [], 0
            q = q.filter(Appointment.vet_id == current_user.vet_id)

        if state.search:
            q = q.join(Appointment.pet).filter(Pet.name.ilike(f"%{state.search}%"))

        status = state.filters.get("status")
        if status is not None:
            q = q.filter(Appointment.status == status)

        vet_id = state.filters.get("vet")
        if vet_id is not None:
            q = q.filter(Appointment.vet_id == vet_id)

        total = q.count()

        sort_map = {
            "id": Appointment.id,
            "scheduled_at": Appointment.scheduled_at,
            "status": Appointment.status,
        }
        col = sort_map.get(state.sort_key or "id", Appointment.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


def show_appointments(master) -> ListWindow | None:
    # Проверка для ветеринара: должен быть привязан к Vet
    if (current_user.role_name == RoleName.VET.value
            and current_user.vet_id is None):
        messagebox.showwarning(
            "Внимание",
            "Ваша учётная запись не связана с ветеринаром.\n"
            "Обратитесь к администратору.",
            parent=master,
        )
        return None

    # Фильтр по статусу
    status_filter_values = [("(все)", None)] + [
        (s.value, s.value) for s in AppointmentStatus
    ]

    # Фильтр по ветеринару — только для admin/registrar
    vet_filter_values: list[tuple[str, int | None]] = [("(все)", None)]
    if has_role(*ADMIN_AND_REGISTRAR):
        try:
            with Session() as session:
                vets = session.query(Vet).order_by(Vet.full_name).all()
                vet_filter_values += [(v.full_name, v.id) for v in vets]
        except Exception:
            pass

    filters = [Filter("status", "Статус", values=status_filter_values, width=18)]
    if has_role(*ADMIN_AND_REGISTRAR):
        filters.append(Filter("vet", "Ветеринар", values=vet_filter_values, width=25))

    def on_add(_selected):
        AppointmentForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        AppointmentForm(master, appointment=selected[0],
                        on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        appt = selected[0]
        with Session() as session:
            visit_count = session.query(Visit).filter(
                Visit.appointment_id == appt.id).count()
        if visit_count > 0:
            raise ValueError(
                f"Нельзя удалить запись: по ней уже создан приём."
            )
        with Session() as session, session.begin():
            a = session.get(Appointment, appt.id)
            if a is not None:
                session.delete(a)

    # Транзакционная операция: перевести запись в 'завершена' и создать приём
    def on_start_visit(selected):
        appt = selected[0]

        if appt.status != AppointmentStatus.SCHEDULED.value:
            raise ValueError(
                f"Нельзя начать приём: запись в статусе «{appt.status}». "
                f"Допустимо только «{AppointmentStatus.SCHEDULED.value}»."
            )

        # Дополнительная проверка: ветеринар может начать только свой приём
        if (current_user.role_name == RoleName.VET.value
                and appt.vet_id != current_user.vet_id):
            raise ValueError("Вы можете начинать приём только по своим записям.")

        # Транзакция: обновить статус + создать Visit
        with Session() as session, session.begin():
            a = session.get(Appointment, appt.id)
            if a is None:
                raise ValueError("Запись не найдена")
            if a.status != AppointmentStatus.SCHEDULED.value:
                raise ValueError("Запись уже не в статусе «запланирована»")

            a.status = AppointmentStatus.COMPLETED.value

            visit = Visit(
                appointment_id=a.id,
                pet_id=a.pet_id,
                vet_id=a.vet_id,
                visit_datetime=datetime.now(),
            )
            session.add(visit)
            session.flush()  # ← получить visit.id
            session.add(Receipt(visit_id=visit.id))  # ← чек в той же транзакции

        messagebox.showinfo(
            "Приём начат",
            f"Запись #{appt.id} переведена в статус «завершена».\n"
            f"Создан приём. Заполните данные приёма в разделе «Приёмы».",
            parent=win,
        )

    actions = []
    if has_role(*ADMIN_AND_REGISTRAR):
        actions.append(Action("Добавить", on_add, roles=ADMIN_AND_REGISTRAR))
        actions.append(Action("Редактировать", on_edit,
                              requires_selection=True,
                              roles=ADMIN_AND_REGISTRAR))
    if has_role(RoleName.VET.value):
        actions.append(Action("Начать приём", on_start_visit,
                              requires_selection=True,
                              roles=(RoleName.VET.value,)))
    actions.append(Action("Удалить", on_delete,
                          requires_selection=True,
                          roles=ADMIN_ONLY,
                          confirm="Удалить запись? Действие необратимо."))

    win = ListWindow(
        master,
        title="Записи на приём",
        columns=[
            Column("id", "ID", getter=lambda a: str(a.id), width=50),
            Column("pet", "Питомец",
                   getter=lambda a: a.pet.name, width=150,
                   sortable=False),
            Column("owner", "Хозяин",
                   getter=lambda a: a.pet.owner.full_name, width=200,
                   sortable=False),
            Column("vet", "Ветеринар",
                   getter=lambda a: a.vet.full_name, width=180,
                   sortable=False),
            Column("scheduled_at", "Дата и время",
                   getter=lambda a: a.scheduled_at.strftime(DATETIME_FORMAT),
                   width=140),
            Column("status", "Статус",
                   getter=lambda a: a.status, width=120),
        ],
        fetch_page=_fetch,
        filters=filters,
        actions=actions,
    )
    return win