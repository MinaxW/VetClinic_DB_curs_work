from __future__ import annotations

from tkinter import messagebox

from app.core.db import Session
from app.models.pet import Breed, Pet, Species
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, Filter, ListWindow, QueryState

from sqlalchemy.orm import joinedload


def _fetch(state: QueryState) -> tuple[list[Breed], int]:
    with Session() as session:
        q = session.query(Breed).join(Species)

        if state.search:
            q = q.filter(Breed.name.ilike(f"%{state.search}%"))
        species_id = state.filters.get("species")
        if species_id is not None:
            q = q.filter(Breed.species_id == species_id)

        total = q.count()

        sort_map = {
            "id": Breed.id,
            "name": Breed.name,
            "species": Species.name,
        }
        col = sort_map.get(state.sort_key or "id", Breed.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = (q.options(joinedload(Breed.species))
                .offset(state.offset).limit(state.limit).all())
        return rows, total


class BreedForm(FormDialog):
    def __init__(self, master, breed: Breed | None = None, on_saved=None):
        self._breed = breed
        self._on_saved = on_saved

        # Загрузка видов для Combobox
        try:
            with Session() as session:
                species_rows = session.query(Species).order_by(Species.name).all()
                self._species_values = [(s.name, s.id) for s in species_rows]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить виды",
                                 parent=master)
            self._species_values = []

        initial = {}
        if breed is not None:
            initial = {"name": breed.name, "species_id": breed.species_id}
        elif self._species_values:
            initial = {"species_id": self._species_values[0][1]}

        super().__init__(
            master,
            title="Порода — редактирование записи" if breed else "Порода — создание записи",
            fields=[
                FieldDef("name", "Название", required=True, width=40),
                FieldDef("species_id", "Вид", kind="combobox", required=True,
                         values=self._species_values, width=35),
            ],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        with Session() as session, session.begin():
            if self._breed is None:
                session.add(Breed(name=values["name"], species_id=values["species_id"]))
            else:
                b = session.get(Breed, self._breed.id)
                if b is None:
                    raise ValueError("Порода не найдена")
                b.name = values["name"]
                b.species_id = values["species_id"]
        if self._on_saved:
            self._on_saved()


def show_breeds(master) -> ListWindow:
    # Фильтр по виду
    try:
        with Session() as session:
            species_rows = session.query(Species).order_by(Species.name).all()
            species_filter_values = [("(все)", None)] + [(s.name, s.id) for s in species_rows]
    except Exception:
        species_filter_values = [("(все)", None)]

    def on_add(_selected):
        BreedForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        BreedForm(master, breed=selected[0],
                  on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        breed = selected[0]
        with Session() as session:
            used = session.query(Pet).filter(Pet.breed_id == breed.id).count()
        if used > 0:
            raise ValueError(
                f"Нельзя удалить породу «{breed.name}»: "
                f"у неё {used} питомцев."
            )
        with Session() as session, session.begin():
            b = session.get(Breed, breed.id)
            if b is not None:
                session.delete(b)

    def getter_species(b: Breed) -> str:
        # species подгружается через relationship; делаем lazy-безопасный доступ
        try:
            return b.species.name
        except Exception:
            return "—"

    win = ListWindow(
        master,
        title="Породы",
        columns=[
            Column("id", "ID", getter=lambda b: str(b.id), width=60),
            Column("species", "Вид", getter=getter_species, width=180,
                   sort_key="species"),
            Column("name", "Название", getter=lambda b: b.name, width=300),
        ],
        fetch_page=_fetch,
        filters=[
            Filter("species", "Вид", values=species_filter_values, width=20),
        ],
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить породу? Действие необратимо."
            ),
        ],
    )
    return win