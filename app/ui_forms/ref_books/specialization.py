from __future__ import annotations

from tkinter import messagebox

from app.core.db import Session
from app.models.vet import Specialization, VetSpecialization
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, ListWindow, QueryState


def _fetch(state: QueryState) -> tuple[list[Specialization], int]:
    with Session() as session:
        q = session.query(Specialization)
        if state.search:
            q = q.filter(Specialization.name.ilike(f"%{state.search}%"))
        total = q.count()
        sort_map = {"id": Specialization.id, "name": Specialization.name}
        col = sort_map.get(state.sort_key or "id", Specialization.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())
        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


class SpecializationForm(FormDialog):
    def __init__(self, master, spec: Specialization | None = None, on_saved=None):
        self._spec = spec
        self._on_saved = on_saved
        initial = {"name": spec.name} if spec else {}
        super().__init__(
            master,
            title="Специализация — редактирование записи" if spec else "Специализация — создание записи",
            fields=[FieldDef("name", "Название", required=True, width=40)],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        with Session() as session, session.begin():
            if self._spec is None:
                session.add(Specialization(name=values["name"]))
            else:
                s = session.get(Specialization, self._spec.id)
                if s is None:
                    raise ValueError("Специализация не найдена")
                s.name = values["name"]
        if self._on_saved:
            self._on_saved()


def show_specializations(master) -> ListWindow:
    def on_add(_selected):
        SpecializationForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        SpecializationForm(master, spec=selected[0],
                           on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        spec = selected[0]
        with Session() as session:
            used = session.query(VetSpecialization).filter(
                VetSpecialization.specialization_id == spec.id
            ).count()
        if used > 0:
            if not messagebox.askokcancel(
                "Подтверждение",
                f"Специализация «{spec.name}» назначена {used} ветеринарам.\n"
                f"При удалении она будет снята у них. Продолжить?",
                parent=win,
            ):
                return
        with Session() as session, session.begin():
            s = session.get(Specialization, spec.id)
            if s is not None:
                session.delete(s)

    win = ListWindow(
        master,
        title="Специализации",
        columns=[
            Column("id", "ID", getter=lambda s: str(s.id), width=60),
            Column("name", "Название", getter=lambda s: s.name, width=400),
        ],
        fetch_page=_fetch,
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить специализацию? Действие необратимо."
            ),
        ],
    )
    return win