from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.models.enums import AppointmentStatus, VetStatus
from app.models.appointment import Appointment
from app.models.pet import Pet
from app.models.vet import Vet

DATETIME_FORMAT = "%Y-%m-%d %H:%M"

# Форма записи
class AppointmentForm(tk.Toplevel):
    def __init__(self, master, appointment: Appointment | None = None,
                 on_saved=None):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title("Запись — редактирование" if appointment else "Запись — создание")
        self.geometry("520x340")
        self.resizable(False, False)

        self._appointment = appointment
        self._on_saved = on_saved

        # Справочники
        try:
            with Session() as session:
                pets = (session.query(Pet)
                        .options(joinedload(Pet.owner))
                        .order_by(Pet.name).all())
                self._pets = [
                    (f"{p.name} — {p.owner.full_name}", p.id)
                    for p in pets
                ]
                if appointment is not None:
                    # При редактировании — показываем всех
                    vets = session.query(Vet).order_by(Vet.full_name).all()
                else:
                    # При создании — только работающие
                    vets = (session.query(Vet)
                            .filter(Vet.status == VetStatus.WORKING.value)
                            .order_by(Vet.full_name).all())
                self._vets = [(f"{v.full_name} ({v.status})", v.id) for v in vets]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить справочники:\n{e}",
                                 parent=master)
            self.destroy()
            return

        self._build()

    def _build(self) -> None:
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        # Питомец
        ttk.Label(frm, text="Питомец*:").grid(row=0, column=0, sticky="w", pady=4)
        self._pet_var = tk.StringVar()
        self._pet_combo = ttk.Combobox(
            frm, textvariable=self._pet_var, state="readonly",
            values=[lbl for lbl, _ in self._pets], width=55,
        )
        self._pet_combo.grid(row=0, column=1, sticky="ew", pady=4)

        # Ветеринар
        ttk.Label(frm, text="Ветеринар*:").grid(row=1, column=0, sticky="w", pady=4)
        self._vet_var = tk.StringVar()
        self._vet_combo = ttk.Combobox(
            frm, textvariable=self._vet_var, state="readonly",
            values=[lbl for lbl, _ in self._vets], width=55,
        )
        self._vet_combo.grid(row=1, column=1, sticky="ew", pady=4)

        # Дата и время
        ttk.Label(frm, text="Дата и время*:").grid(row=2, column=0, sticky="w", pady=4)
        self._dt_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self._dt_var, width=25).grid(
            row=2, column=1, sticky="w", pady=4)
        ttk.Label(frm, text="Формат: YYYY-MM-DD HH:MM",
                  foreground="gray").grid(row=2, column=1, sticky="e", pady=4)

        # Статус
        ttk.Label(frm, text="Статус*:").grid(row=3, column=0, sticky="w", pady=4)
        self._status_var = tk.StringVar()
        status_values = [s.value for s in AppointmentStatus]
        ttk.Combobox(
            frm, textvariable=self._status_var, state="readonly",
            values=status_values, width=20,
        ).grid(row=3, column=1, sticky="w", pady=4)

        # Кнопки
        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right")

        # Заполнение
        if self._appointment is not None:
            pet_label = next(
                (lbl for lbl, pid in self._pets if pid == self._appointment.pet_id),
                self._pets[0][0] if self._pets else "",
            )
            self._pet_var.set(pet_label)

            vet_label = next(
                (lbl for lbl, vid in self._vets if vid == self._appointment.vet_id),
                self._vets[0][0] if self._vets else "",
            )
            self._vet_var.set(vet_label)

            self._dt_var.set(self._appointment.scheduled_at.strftime(DATETIME_FORMAT))
            self._status_var.set(self._appointment.status)
        else:
            if self._pets:
                self._pet_var.set(self._pets[0][0])
            if self._vets:
                self._vet_var.set(self._vets[0][0])
            self._dt_var.set(datetime.now().strftime(DATETIME_FORMAT))
            self._status_var.set(AppointmentStatus.SCHEDULED.value)

    def _save(self) -> None:
        pet_id = next(
            (pid for lbl, pid in self._pets if lbl == self._pet_var.get()), None
        )
        vet_id = next(
            (vid for lbl, vid in self._vets if lbl == self._vet_var.get()), None
        )
        if pet_id is None:
            messagebox.showwarning("Внимание", "Выберите питомца", parent=self)
            return
        if vet_id is None:
            messagebox.showwarning("Внимание", "Выберите ветеринара", parent=self)
            return

        dt_raw = self._dt_var.get().strip()
        try:
            scheduled_at = datetime.strptime(dt_raw, DATETIME_FORMAT)
        except ValueError:
            messagebox.showwarning(
                "Внимание",
                "Неверный формат даты-времени. Ожидается YYYY-MM-DD HH:MM",
                parent=self,
            )
            return

        status = self._status_var.get()
        if status not in [s.value for s in AppointmentStatus]:
            messagebox.showwarning("Внимание", "Выберите статус", parent=self)
            return

        try:
            with Session() as session, session.begin():
                vet = session.get(Vet, vet_id)
                if vet is None:
                    raise ValueError("Ветеринар не найден")
                if vet.status != VetStatus.WORKING.value:
                    raise ValueError(
                        f"Ветеринар «{vet.full_name}» в данный момент не работает. "
                        f"Нельзя назначить запись."
                    )

                if self._appointment is None:
                    session.add(Appointment(
                        pet_id=pet_id,
                        vet_id=vet_id,
                        scheduled_at=scheduled_at,
                        status=status,
                    ))
                else:
                    a = session.get(Appointment, self._appointment.id)
                    if a is None:
                        raise ValueError("Запись не найдена")
                    a.pet_id = pet_id
                    a.vet_id = vet_id
                    a.scheduled_at = scheduled_at
                    a.status = status
        except ValueError as e:
            messagebox.showwarning("Внимание", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось сохранить", parent=self)
            return

        if self._on_saved:
            self._on_saved()
        master = self.master
        self.destroy()
        master.lift()
        master.focus_force()