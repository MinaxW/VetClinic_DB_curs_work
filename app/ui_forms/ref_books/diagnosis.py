from __future__ import annotations

from tkinter import messagebox

from app.core.db import Session
from app.models.visit import Diagnosis, Visit
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, ListWindow, QueryState


def _fetch(state: QueryState) -> tuple[list[Diagnosis], int]:
    with Session() as session:
        q = session.query(Diagnosis)
        if state.search:
            q = q.filter(Diagnosis.name.ilike(f"%{state.search}%"))
        total = q.count()
        sort_map = {"id": Diagnosis.id, "name": Diagnosis.name}
        col = sort_map.get(state.sort_key or "id", Diagnosis.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())
        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


class DiagnosisForm(FormDialog):
    def __init__(self, master, diag: Diagnosis | None = None, on_saved=None):
        self._diag = diag
        self._on_saved = on_saved
        initial = {"name": diag.name} if diag else {}
        super().__init__(
            master,
            title="Диагноз — редактирование" if diag else "Диагноз — создание",
            fields=[FieldDef("name", "Название", required=True, width=50)],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        with Session() as session, session.begin():
            if self._diag is None:
                session.add(Diagnosis(name=values["name"]))
            else:
                d = session.get(Diagnosis, self._diag.id)
                if d is None:
                    raise ValueError("Диагноз не найден")
                d.name = values["name"]
        if self._on_saved:
            self._on_saved()


def show_diagnosis(master) -> ListWindow:
    def on_add(_selected):
        DiagnosisForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        DiagnosisForm(master, diag=selected[0],
                      on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        diag = selected[0]
        with Session() as session:
            used = session.query(Visit).filter(Visit.diagnosis_id == diag.id).count()
        if used > 0:
            raise ValueError(
                f"Нельзя удалить диагноз «{diag.name}»: "
                f"есть {used} приёмов с ним."
            )
        with Session() as session, session.begin():
            d = session.get(Diagnosis, diag.id)
            if d is not None:
                session.delete(d)

    win = ListWindow(
        master,
        title="Диагнозы",
        columns=[
            Column("id", "ID", getter=lambda d: str(d.id), width=60),
            Column("name", "Название", getter=lambda d: d.name, width=450),
        ],
        fetch_page=_fetch,
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить диагноз? Действие необратимо."
            ),
        ],
    )
    return win