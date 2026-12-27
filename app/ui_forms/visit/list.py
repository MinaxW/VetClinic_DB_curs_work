from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.core.user_session_state import current_user
from app.models.enums import RoleName
from app.models.visit import Diagnosis, Visit
from app.models.pet import Pet
from app.models.sales import Receipt
from app.models.conclusion import VetConclusion
from app.models.vet import Vet
from app.services.permissions import ADMIN_AND_REGISTRAR, ADMIN_ONLY, has_role
from app.ui_forms.visit.form import CreateVisitDialog, VisitForm
from app.ui_forms.widgets.list_window import (
    Action, Column, Filter, ListWindow, QueryState,
)

DATETIME_FORMAT = "%Y-%m-%d %H:%M"

def _fetch(state: QueryState) -> tuple[list[Visit], int]:
    with Session() as session:
        q = session.query(Visit).options(
            joinedload(Visit.pet).joinedload(Pet.owner),
            joinedload(Visit.vet),
            joinedload(Visit.diagnosis),
            joinedload(Visit.conclusion),
        )

        # Ролевая фильтрация: ветеринар видит только свои приёмы
        if current_user.role_name == RoleName.VET.value:
            if current_user.vet_id is None:
                return [], 0
            q = q.filter(Visit.vet_id == current_user.vet_id)

        if state.search:
            q = q.join(Visit.pet).filter(Pet.name.ilike(f"%{state.search}%"))

        vet_id = state.filters.get("vet")
        if vet_id is not None:
            q = q.filter(Visit.vet_id == vet_id)

        diagnosis_id = state.filters.get("diagnosis")
        if diagnosis_id is not None:
            q = q.filter(Visit.diagnosis_id == diagnosis_id)

        total = q.count()

        sort_map = {"id": Visit.id, "visit_datetime": Visit.visit_datetime}
        col = sort_map.get(state.sort_key or "id", Visit.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


def show_visits(master) -> ListWindow | None:
    # Ветеринар должен быть привязан к Vet
    if (current_user.role_name == RoleName.VET.value
            and current_user.vet_id is None):
        messagebox.showwarning(
            "Внимание",
            "Ваша учётная запись не связана с ветеринаром.\n"
            "Обратитесь к администратору.",
            parent=master,
        )
        return None

    # Фильтр по диагнозу
    diagnosis_filter_values: list[tuple[str, int | None]] = [("(все)", None)]
    try:
        with Session() as session:
            diags = session.query(Diagnosis).order_by(Diagnosis.name).all()
            diagnosis_filter_values += [(d.name, d.id) for d in diags]
    except Exception:
        pass

    # Фильтр по ветеринару — только для admin/registrar
    vet_filter_values: list[tuple[str, int | None]] = [("(все)", None)]
    if has_role(*ADMIN_AND_REGISTRAR):
        try:
            with Session() as session:
                vets = session.query(Vet).order_by(Vet.full_name).all()
                vet_filter_values += [(v.full_name, v.id) for v in vets]
        except Exception:
            pass

    filters = [Filter("diagnosis", "Диагноз",
                      values=diagnosis_filter_values, width=22)]
    if has_role(*ADMIN_AND_REGISTRAR):
        filters.append(Filter("vet", "Ветеринар",
                              values=vet_filter_values, width=22))

    def on_add(_selected):
        CreateVisitDialog(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        VisitForm(master, visit=selected[0],
                  on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        visit = selected[0]
        with Session() as session:
            receipt_count = session.query(Receipt).filter(
                Receipt.visit_id == visit.id).count()
        if receipt_count > 0:
            raise ValueError(
                "Нельзя удалить приём: у него есть чек. "
            )
        with Session() as session, session.begin():
            v = session.get(Visit, visit.id)
            if v is not None:
                session.delete(v)

    def on_receipt(selected):
        visit = selected[0]
        from app.ui_forms.visit.receipt_window import show_receipt
        show_receipt(master, visit.id)

    edit_roles = ADMIN_AND_REGISTRAR + (RoleName.VET.value,)

    actions = []
    if has_role(*ADMIN_AND_REGISTRAR):
        actions.append(Action("Добавить", on_add, roles=ADMIN_AND_REGISTRAR))
    actions.append(Action("Редактировать", on_edit,
                          requires_selection=True, roles=edit_roles))
    if has_role(*ADMIN_AND_REGISTRAR):
        actions.append(Action("Чек", on_receipt,
                              requires_selection=True,
                              roles=ADMIN_AND_REGISTRAR))
    actions.append(Action("Удалить", on_delete,
                          requires_selection=True,
                          roles=ADMIN_ONLY,
                          confirm="Удалить приём? Действие необратимо."))

    def getter_diagnosis(v: Visit) -> str:
        return v.diagnosis.name if v.diagnosis else "—"

    def getter_conclusion(v: Visit) -> str:
        return "да" if v.conclusion else "—"

    win = ListWindow(
        master,
        title="Приёмы",
        columns=[
            Column("id", "ID", getter=lambda v: str(v.id), width=50),
            Column("pet", "Питомец",
                   getter=lambda v: v.pet.name, width=150, sortable=False),
            Column("owner", "Хозяин",
                   getter=lambda v: v.pet.owner.full_name, width=180,
                   sortable=False),
            Column("vet", "Ветеринар",
                   getter=lambda v: v.vet.full_name, width=180,
                   sortable=False),
            Column("visit_datetime", "Дата и время",
                   getter=lambda v: v.visit_datetime.strftime(DATETIME_FORMAT),
                   width=140),
            Column("diagnosis", "Диагноз", getter=getter_diagnosis,
                   width=180, sortable=False),
            Column("conclusion", "Заключение", getter=getter_conclusion,
                   width=100, sortable=False),
        ],
        fetch_page=_fetch,
        filters=filters,
        actions=actions,
    )
    return win