from __future__ import annotations

from app.core.db import Session
from app.models.pet import Breed, Pet, Species
from app.services.permissions import ADMIN_ONLY
from app.ui_forms.widgets.form_dialog import FieldDef, FormDialog
from app.ui_forms.widgets.list_window import Action, Column, ListWindow, QueryState


def _fetch(state: QueryState) -> tuple[list[Species], int]:
    with Session() as session:
        q = session.query(Species)
        if state.search:
            q = q.filter(Species.name.ilike(f"%{state.search}%"))
        total = q.count()
        sort_map = {"id": Species.id, "name": Species.name}
        col = sort_map.get(state.sort_key or "id", Species.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())
        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


class SpeciesForm(FormDialog):
    def __init__(self, master, species: Species | None = None, on_saved=None):
        self._species = species
        self._on_saved = on_saved
        initial = {"name": species.name} if species else {}
        super().__init__(
            master,
            title="Вид — редактирование записи" if species else "Вид — создание записи",
            fields=[FieldDef("name", "Название", required=True, width=40)],
            initial=initial,
            on_save=self._save,
        )

    def _save(self, values: dict) -> None:
        with Session() as session, session.begin():
            if self._species is None:
                session.add(Species(name=values["name"]))
            else:
                s = session.get(Species, self._species.id)
                if s is None:
                    raise ValueError("Вид не найден")
                s.name = values["name"]
        if self._on_saved:
            self._on_saved()


def show_species(master) -> ListWindow:
    def on_add(_selected):
        SpeciesForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        SpeciesForm(master, species=selected[0],
                    on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        sp = selected[0]
        with Session() as session:
            breed_count = session.query(Breed).filter(Breed.species_id == sp.id).count()
            pet_count = session.query(Pet).filter(Pet.species_id == sp.id).count()
        if breed_count > 0 or pet_count > 0:
            raise ValueError(
                f"Нельзя удалить вид «{sp.name}»: "
                f"у него {breed_count} пород и {pet_count} питомцев."
            )
        with Session() as session, session.begin():
            s = session.get(Species, sp.id)
            if s is not None:
                session.delete(s)

    win = ListWindow(
        master,
        title="Виды животных",
        columns=[
            Column("id", "ID", getter=lambda s: str(s.id), width=60),
            Column("name", "Название", getter=lambda s: s.name, width=400),
        ],
        fetch_page=_fetch,
        actions=[
            Action("Добавить", on_add, roles=ADMIN_ONLY),
            Action("Редактировать", on_edit, requires_selection=True, roles=ADMIN_ONLY),
            Action("Удалить", on_delete, requires_selection=True, roles=ADMIN_ONLY,
                   confirm="Удалить вид? Действие необратимо."
            ),
        ],
    )
    return win