from __future__ import annotations

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.models.enums import PetGender
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.pet import Pet, Species, Breed
from app.services.permissions import ADMIN_AND_REGISTRAR, ADMIN_ONLY
from app.ui_forms.pet.form import PetForm
from app.ui_forms.widgets.list_window import (
    Action, Column, Filter, ListWindow, QueryState,
)

def _fetch(state: QueryState) -> tuple[list[Pet], int]:
    with Session() as session:
        q = session.query(Pet).options(
            joinedload(Pet.species),
            joinedload(Pet.breed),
            joinedload(Pet.owner),
        )

        if state.search:
            q = q.filter(Pet.name.ilike(f"%{state.search}%"))

        species_id = state.filters.get("species")
        if species_id is not None:
            q = q.filter(Pet.species_id == species_id)

        breed_id = state.filters.get("breed")
        if breed_id is not None:
            q = q.filter(Pet.breed_id == breed_id)

        gender = state.filters.get("gender")
        if gender is not None:
            q = q.filter(Pet.gender == gender)

        total = q.count()

        sort_map = {"id": Pet.id, "name": Pet.name, "age": Pet.age}
        col = sort_map.get(state.sort_key or "id", Pet.id)
        q = q.order_by(col.desc() if state.sort_dir == "desc" else col.asc())

        rows = q.offset(state.offset).limit(state.limit).all()
        return rows, total


def show_pets(master) -> ListWindow:
    # Значения для фильтра «Вид»
    try:
        with Session() as session:
            species_rows = session.query(Species).order_by(Species.name).all()
            species_filter_values = [("(все)", None)] + [
                (s.name, s.id) for s in species_rows
            ]
    except Exception:
        species_filter_values = [("(все)", None)]

    # Значения для фильтра «Порода»
    try:
        with Session() as session:
            breed_rows = (session.query(Breed)
                          .order_by(Breed.name).all())
            breed_filter_values = [("(все)", None)] + [
                (f"{b.name}", b.id) for b in breed_rows
            ]
    except Exception:
        breed_filter_values = [("(все)", None)]

    gender_filter_values = [
        ("(все)", None),
        (PetGender.MALE.value, PetGender.MALE.value),
        (PetGender.FEMALE.value, PetGender.FEMALE.value),
    ]

    def on_add(_selected):
        PetForm(master, on_saved=lambda: win._reload(reset_page=False))

    def on_edit(selected):
        PetForm(master, pet=selected[0],
                on_saved=lambda: win._reload(reset_page=False))

    def on_delete(selected):
        pet = selected[0]
        with Session() as session:
            appt_count = session.query(Appointment).filter(
                Appointment.pet_id == pet.id).count()
            visit_count = session.query(Visit).filter(
                Visit.pet_id == pet.id).count()
        if appt_count > 0 or visit_count > 0:
            raise ValueError(
                f"Нельзя удалить питомца «{pet.name}»: "
                f"у него {appt_count} записей и {visit_count} приёмов."
            )
        with Session() as session, session.begin():
            p = session.get(Pet, pet.id)
            if p is not None:
                session.delete(p)

    win = ListWindow(
        master,
        title="Питомцы",
        columns=[
            Column("id", "ID", getter=lambda p: str(p.id), width=50),
            Column("name", "Кличка", getter=lambda p: p.name, width=150),
            Column("species", "Вид", getter=lambda p: p.species.name, width=120,
                   sortable=False),
            Column("breed", "Порода",
                   getter=lambda p: p.breed.name if p.breed else "—",
                   width=150, sortable=False),
            Column("gender", "Пол", getter=lambda p: p.gender, width=60,
                   sortable=False),
            Column("age", "Возраст",
                   getter=lambda p: str(p.age) if p.age is not None else "—",
                   width=80),
            Column("owner", "Хозяин",
                   getter=lambda p: p.owner.full_name, width=200,
                   sortable=False),
        ],
        fetch_page=_fetch,
        filters=[
            Filter("species", "Вид", values=species_filter_values, width=18),
            Filter("gender", "Пол", values=gender_filter_values, width=8),
            Filter("breed", "Порода", values=breed_filter_values, width=25),
        ],
        actions=[
            Action("Добавить", on_add, roles=ADMIN_AND_REGISTRAR),
            Action("Редактировать", on_edit, requires_selection=True,
                   roles=ADMIN_AND_REGISTRAR),
            Action("Удалить", on_delete, requires_selection=True,
                   roles=ADMIN_ONLY,
                   confirm="Удалить питомца? Действие необратимо."
                   ),
        ],
    )
    return win