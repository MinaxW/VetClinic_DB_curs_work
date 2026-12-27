from __future__ import annotations

from app.core.db import Session
from app.models.enums import ServiceStatus
from app.models.sales import ReceiptItem
from app.models.service import Service
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, Filter, ListWindow, QueryState
from app.ui_forms.widgets.validators import parse_decimal, validate_price


def _status_values():
    return [(s.value, s.value) for s in ServiceStatus]


def _fetch(state: QueryState) -> tuple[list[Service], int]:
    with Session() as session:
        q = session.query(Service)
        if state.search:
            q = q.filter(Service.name.ilike(f"%{state.search}%"))
        status = state.filters.get("status")
        if status is not None:
            q = q.filter(Service.status == status)
        total = q.count()

        sort_map = {"id": Service.id, "name": Service.name, "price": Service.price}
        col = sort_map.get(state.sort_key or "id", Service.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


class ServiceForm(FormDialog):
    def __init__(self, master, service: Service | None = None, on_saved=None):
        self._service = service
        self._on_saved = on_saved
        initial = {}
        if service is not None:
            initial = {
                "name": service.name,
                "price": str(service.price),
                "status": service.status,
            }
        super().__init__(
            master,
            title="Услуга — редактирование записи" if service else "Услуга — создание записи",
            fields=[
                FieldDef("name", "Название", required=True, width=40),
                FieldDef("price", "Цена", required=True, width=15,
                         validator=validate_price),
                FieldDef("status", "Статус", kind="combobox", required=True,
                         values=_status_values(), width=20),
            ],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        price = parse_decimal(values["price"])
        with Session() as session, session.begin():
            if self._service is None:
                session.add(Service(
                    name=values["name"], price=price, status=values["status"],
                ))
            else:
                s = session.get(Service, self._service.id)
                if s is None:
                    raise ValueError("Услуга не найдена")
                s.name = values["name"]
                s.price = price
                s.status = values["status"]
        if self._on_saved:
            self._on_saved()


def show_services(master) -> ListWindow:
    def on_add(_selected):
        ServiceForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        ServiceForm(master, service=selected[0],
                    on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        svc = selected[0]
        with Session() as session:
            used = session.query(ReceiptItem).filter(ReceiptItem.service_id == svc.id).count()
        if used > 0:
            raise ValueError(
                f"Нельзя удалить услугу «{svc.name}»: она используется в {used} позициях чеков."
            )
        with Session() as session, session.begin():
            s = session.get(Service, svc.id)
            if s is not None:
                session.delete(s)

    win = ListWindow(
        master,
        title="Услуги",
        columns=[
            Column("id", "ID", getter=lambda s: str(s.id), width=50),
            Column("name", "Название", getter=lambda s: s.name, width=300),
            Column("price", "Цена", getter=lambda s: f"{s.price:.2f}", width=100),
            Column("status", "Статус", getter=lambda s: s.status, width=140),
        ],
        fetch_page=_fetch,
        filters=[Filter("status", "Статус",
                        values=[("(все)", None)] + _status_values(), width=20)],
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить услугу? Действие необратимо."),
        ],
    )
    return win