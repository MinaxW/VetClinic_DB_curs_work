from __future__ import annotations

from app.core.db import Session
from app.models.enums import MedicineStatus
from app.models.medicine import Medicine
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, Filter, ListWindow, QueryState
from app.ui_forms.widgets.validators import parse_decimal, validate_price
from sqlalchemy import func


def _status_values():
    return [(s.value, s.value) for s in MedicineStatus]


def _fetch(state: QueryState) -> tuple[list[Medicine], int]:
    with Session() as session:
        q = session.query(Medicine)

        status = state.filters.get("status")
        if status is not None:
            q = q.filter(Medicine.status == status)

        total = q.count()

        # Полнотекстовый поиск по названию, форме выпуска и производителю
        if state.search.strip():
            ts_query = func.plainto_tsquery(
                "russian",
                state.search.strip(),
            )

            q = q.filter(
                Medicine.search_vector.op("@@")(ts_query)
            )

            rank = func.ts_rank_cd(
                Medicine.search_vector,
                ts_query,
                32,
            )
            q = q.order_by(rank.desc(), Medicine.name.asc())
        else:
            sort_map = {
                "id": Medicine.id,
                "name": Medicine.name,
                "price": Medicine.price,
            }
            col = sort_map.get(state.sort_key or "id", Medicine.id)
            q = q.order_by(
                col.desc() if state.sort_dir == "desc" else col.asc()
            )

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


class MedicineForm(FormDialog):
    def __init__(self, master, medicine: Medicine | None = None, on_saved=None):
        self._medicine = medicine
        self._on_saved = on_saved
        initial = {}
        if medicine is not None:
            initial = {
                "name": medicine.name,
                "form": medicine.form,
                "manufacturer": medicine.manufacturer,
                "price": str(medicine.price),
                "status": medicine.status,
            }
        super().__init__(
            master,
            title="Лекарство — редактирование записи" if medicine else "Лекарство — создание записи",
            fields=[
                FieldDef("name", "Название", required=True, width=40),
                FieldDef("form", "Форма выпуска", required=True, width=30),
                FieldDef("manufacturer", "Производитель", required=True, width=30),
                FieldDef("price", "Цена", required=True, width=15,
                         validator=validate_price),
                FieldDef("status", "Статус", kind="combobox", required=True,
                         values=_status_values(), width=25),
            ],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        price = parse_decimal(values["price"])
        with Session() as session, session.begin():
            if self._medicine is None:
                session.add(Medicine(
                    name=values["name"],
                    form=values["form"],
                    manufacturer=values["manufacturer"],
                    price=price,
                    status=values["status"],
                ))
            else:
                m = session.get(Medicine, self._medicine.id)
                if m is None:
                    raise ValueError("Лекарство не найдено")
                m.name = values["name"]
                m.form = values["form"]
                m.manufacturer = values["manufacturer"]
                m.price = price
                m.status = values["status"]
        if self._on_saved:
            self._on_saved()


def show_medicines(master) -> ListWindow:
    def on_add(_selected):
        MedicineForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        MedicineForm(master, medicine=selected[0],
                     on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        med = selected[0]
        # Проверка FK: если лекарство есть в позициях чеков
        from app.models.sales import ReceiptItem
        with Session() as session:
            used = session.query(ReceiptItem).filter(ReceiptItem.medicine_id == med.id).count()
        if used > 0:
            raise ValueError(
                f"Нельзя удалить лекарство «{med.name}»: оно используется в {used} позициях чеков."
            )
        with Session() as session, session.begin():
            m = session.get(Medicine, med.id)
            if m is not None:
                session.delete(m)

    win = ListWindow(
        master,
        title="Лекарства",
        columns=[
            Column("id", "ID", getter=lambda m: str(m.id), width=50),
            Column("name", "Название", getter=lambda m: m.name, width=200),
            Column("form", "Форма", getter=lambda m: m.form, width=120, sortable=False),
            Column("manufacturer", "Производитель", getter=lambda m: m.manufacturer,
                   width=150, sortable=False),
            Column("price", "Цена", getter=lambda m: f"{m.price:.2f}", width=90),
            Column("status", "Статус", getter=lambda m: m.status, width=140),
        ],
        fetch_page=_fetch,
        filters=[Filter("status", "Статус",
                        values=[("(все)", None)] + _status_values(), width=20)],
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить лекарство? Действие необратимо."),
        ],
    )
    return win