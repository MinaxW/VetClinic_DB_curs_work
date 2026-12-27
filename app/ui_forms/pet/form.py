from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.db import Session

from app.models.enums import PetGender
from app.models.pet import Pet, Species, Breed
from app.models.owner import Owner


# Форма питомца (отдельный класс из-за зависимого Combobox)
class PetForm(tk.Toplevel):
    def __init__(self, master, pet: Pet | None = None, on_saved=None):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title("Питомец — редактирование записи" if pet else "Питомец — создание записи")
        self.geometry("460x420")
        self.resizable(False, False)

        self._pet = pet
        self._on_saved = on_saved

        # Предзагрузка справочников
        try:
            with Session() as session:
                owners = session.query(Owner).order_by(Owner.full_name).all()
                self._owners: list[tuple[str, int]] = [
                    (f"{o.full_name} ({o.phone})", o.id) for o in owners
                ]
                species_rows = session.query(Species).order_by(Species.name).all()
                self._species: list[tuple[str, int]] = [
                    (s.name, s.id) for s in species_rows
                ]
                breed_rows = session.query(Breed).order_by(Breed.name).all()
                self._all_breeds: list[tuple[str, int, int]] = [
                    (b.name, b.id, b.species_id) for b in breed_rows
                ]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить справочники",
                                 parent=master)
            self.destroy()
            return

        self._build()
        self._on_species_change()   # стартовая загрузка пород

    def _build(self) -> None:
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        # Владелец
        ttk.Label(frm, text="Хозяин*:").grid(row=0, column=0, sticky="w", pady=4)
        self._owner_var = tk.StringVar()
        self._owner_combo = ttk.Combobox(
            frm, textvariable=self._owner_var, state="readonly",
            values=[lbl for lbl, _ in self._owners], width=45,
        )
        self._owner_combo.grid(row=0, column=1, sticky="ew", pady=4)

        # Кличка
        ttk.Label(frm, text="Кличка*:").grid(row=1, column=0, sticky="w", pady=4)
        self._name_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self._name_var, width=45).grid(
            row=1, column=1, sticky="ew", pady=4)

        # Вид
        ttk.Label(frm, text="Вид*:").grid(row=2, column=0, sticky="w", pady=4)
        self._species_var = tk.StringVar()
        self._species_combo = ttk.Combobox(
            frm, textvariable=self._species_var, state="readonly",
            values=[lbl for lbl, _ in self._species], width=45,
        )
        self._species_combo.grid(row=2, column=1, sticky="ew", pady=4)
        self._species_combo.bind("<<ComboboxSelected>>",
                                 lambda e: self._on_species_change())

        # Порода (зависит от вида)
        ttk.Label(frm, text="Порода:").grid(row=3, column=0, sticky="w", pady=4)
        self._breed_var = tk.StringVar()
        self._breed_combo = ttk.Combobox(
            frm, textvariable=self._breed_var, state="readonly", width=45,
        )
        self._breed_combo.grid(row=3, column=1, sticky="ew", pady=4)

        # Пол
        ttk.Label(frm, text="Пол*:").grid(row=4, column=0, sticky="w", pady=4)
        self._gender_var = tk.StringVar()
        ttk.Combobox(
            frm, textvariable=self._gender_var, state="readonly",
            values=[PetGender.MALE.value, PetGender.FEMALE.value], width=10,
        ).grid(row=4, column=1, sticky="w", pady=4)

        # Возраст
        ttk.Label(frm, text="Возраст:").grid(row=5, column=0, sticky="w", pady=4)
        self._age_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self._age_var, width=10).grid(
            row=5, column=1, sticky="w", pady=4)

        # Кнопки
        btns = ttk.Frame(frm)
        btns.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right")

        # Если открыто на редактирование — заполняем
        if self._pet is not None:
            owner_label = next(
                (lbl for lbl, oid in self._owners if oid == self._pet.owner_id),
                self._owners[0][0] if self._owners else "",
            )
            self._owner_var.set(owner_label)

            species_label = next(
                (lbl for lbl, sid in self._species if sid == self._pet.species_id),
                self._species[0][0] if self._species else "",
            )
            self._species_var.set(species_label)

            self._name_var.set(self._pet.name)
            self._gender_var.set(self._pet.gender)
            if self._pet.age is not None:
                self._age_var.set(str(self._pet.age))
        else:
            # По умолчанию
            if self._owners:
                self._owner_var.set(self._owners[0][0])
            if self._species:
                self._species_var.set(self._species[0][0])

    def _current_species_id(self) -> int | None:
        lbl = self._species_var.get()
        return next((sid for l, sid in self._species if l == lbl), None)

    # Перезагружает список пород при смене вида
    def _on_species_change(self) -> None:
        species_id = self._current_species_id()
        if species_id is None:
            self._breed_combo["values"] = ["—"]
            self._breed_var.set("—")
            return

        breeds = [(name, bid) for name, bid, sid in self._all_breeds
                  if sid == species_id]
        labels = ["—"] + [name for name, _ in breeds]
        self._breed_combo["values"] = labels

        # если редактируем и порода этого вида — оставляем; иначе "—"
        if self._pet is not None and self._pet.breed_id is not None:
            initial_label = next(
                (name for name, bid in breeds if bid == self._pet.breed_id),
                None,
            )
            self._breed_var.set(initial_label or "—")
        else:
            self._breed_var.set("—")

    def _current_breed_id(self) -> int | None:
        lbl = self._breed_var.get()
        if not lbl or lbl == "—":
            return None
        species_id = self._current_species_id()
        return next(
            (bid for name, bid, sid in self._all_breeds
             if name == lbl and sid == species_id),
            None,
        )

    def _save(self) -> None:
        owner_id = next(
            (oid for lbl, oid in self._owners if lbl == self._owner_var.get()),
            None,
        )
        if owner_id is None:
            messagebox.showwarning("Внимание", "Выберите хозяина", parent=self)
            return

        name = self._name_var.get().strip()
        if not name:
            messagebox.showwarning("Внимание", "Укажите кличку", parent=self)
            return

        species_id = self._current_species_id()
        if species_id is None:
            messagebox.showwarning("Внимание", "Выберите вид", parent=self)
            return

        gender = self._gender_var.get()
        if gender not in (PetGender.MALE.value, PetGender.FEMALE.value):
            messagebox.showwarning("Внимание", "Выберите пол", parent=self)
            return

        age_raw = self._age_var.get().strip()
        age: int | None = None
        if age_raw:
            try:
                age = int(age_raw)
            except ValueError:
                messagebox.showwarning("Внимание",
                                       "Возраст — целое число", parent=self)
                return
            if age < 0:
                messagebox.showwarning("Внимание",
                                       "Возраст не может быть отрицательным",
                                       parent=self)
                return

        breed_id = self._current_breed_id()

        try:
            with Session() as session, session.begin():
                if self._pet is None:
                    session.add(Pet(
                        owner_id=owner_id,
                        name=name,
                        species_id=species_id,
                        breed_id=breed_id,
                        gender=gender,
                        age=age,
                    ))
                else:
                    p = session.get(Pet, self._pet.id)
                    if p is None:
                        raise ValueError("Питомец не найден")
                    p.owner_id = owner_id
                    p.name = name
                    p.species_id = species_id
                    p.breed_id = breed_id
                    p.gender = gender
                    p.age = age
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось сохранить:\n{e}", parent=self)
            return

        if self._on_saved:
            self._on_saved()
        master = self.master
        self.destroy()
        master.lift()
        master.focus_force()