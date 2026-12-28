from __future__ import annotations

from sqlalchemy.exc import IntegrityError

from app.core.db import Session
from app.models.owner import Owner
from app.services.permissions import ADMIN_AND_REGISTRAR, ADMIN_ONLY
from app.ui_forms.owner.form import OwnerForm
from app.ui_forms.widgets.list_window import (
    Action, Column, ListWindow, QueryState,
)


def _fetch(state: QueryState) -> tuple[list[Owner], int]:
    with Session() as session:
        q = session.query(Owner)

        if state.search:
            q = q.filter(Owner.full_name.ilike(f"%{state.search}%"))

        total = q.count()

        sort_map = {
            "id": Owner.id,
            "full_name": Owner.full_name,
            "phone": Owner.phone,
            "email": Owner.email,
        }
        col = sort_map.get(state.sort_key or "id", Owner.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


def show_owners(master) -> ListWindow:
    def on_add(_selected):
        OwnerForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        if not selected:
            return
        OwnerForm(master, owner=selected[0],
                  on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        if not selected:
            return
        owner = selected[0]
        try:
            with Session() as session, session.begin():
                o = session.get(Owner, owner.id)
                if o is None:
                    raise ValueError("Хозяин не найден")
                session.delete(o)
        except IntegrityError as e:
            orig = e.orig
            constraint = getattr(
                getattr(orig, "diag", None),
                "constraint_name",
                None
            )

            if constraint == "pet_owner_id_fkey":
                raise ValueError(
                    f"Нельзя удалить хозяина «{owner.full_name}»: "
                    "у него есть питомцы. "
                    "Сначала удалите или переназначьте питомцев."
                )

            raise

    win = ListWindow(
        master,
        title="Хозяева",
        columns=[
            Column("id", "ID", getter=lambda o: str(o.id),
                   width=50),
            Column("full_name", "ФИО", getter=lambda o: o.full_name, width=250),
            Column("phone", "Телефон", getter=lambda o: o.phone, width=150),
            Column("email", "Email", getter=lambda o: o.email or "—", width=200),
            Column("address", "Адрес", getter=lambda o: o.address or "—",
                   width=250, sortable=False),
        ],
        fetch_page=_fetch,
        actions=[
            Action("Добавить", on_add, roles=ADMIN_AND_REGISTRAR),
            Action("Редактировать", on_edit, requires_selection=True,
                   roles=ADMIN_AND_REGISTRAR),
            Action("Удалить", on_delete, requires_selection=True,
                   roles=ADMIN_ONLY,
                   confirm="Удалить хозяина? Действие необратимо."),
        ]
    )
    return win