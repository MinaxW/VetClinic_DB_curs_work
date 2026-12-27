from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.models.visit import Diagnosis, Visit
from app.models.pet import Pet
from app.models.sales import Receipt
from app.models.conclusion import VetConclusion
from app.models.vet import Vet

DATETIME_FORMAT = "%Y-%m-%d %H:%M"

# Форма редактирования приёма
class VisitForm(tk.Toplevel):
    def __init__(self, master, visit: Visit, on_saved=None):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title(f"Приём #{visit.id} — редактирование")
        self.geometry("560x540")
        self.resizable(False, False)

        self._visit_id = visit.id
        self._on_saved = on_saved

        try:
            with Session() as session:
                diags = session.query(Diagnosis).order_by(Diagnosis.name).all()
                self._diagnoses: list[tuple[str, int]] = [("(не указан)", -1)] + [
                    (d.name, d.id) for d in diags
                ]
                v = session.get(Visit, visit.id)
                if v is None:
                    messagebox.showerror("Ошибка", "Приём не найден", parent=master)
                    self.destroy()
                    return
                self._initial_complaints = v.complaints or ""
                self._initial_diagnosis_id = v.diagnosis_id
                self._initial_dt = v.visit_datetime
                self._initial_conclusion = v.conclusion.text if v.conclusion else ""
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить данные:\n{e}",
                                 parent=master)
            self.destroy()
            return

        self._build()

    def _build(self):
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Дата и время*:").grid(row=0, column=0, sticky="w", pady=4)
        self._dt_var = tk.StringVar(
            value=self._initial_dt.strftime(DATETIME_FORMAT))
        ttk.Entry(frm, textvariable=self._dt_var, width=25).grid(
            row=0, column=1, sticky="w", pady=4)

        ttk.Label(frm, text="Диагноз:").grid(row=1, column=0, sticky="w", pady=4)
        diag_label = next(
            (lbl for lbl, did in self._diagnoses if did == self._initial_diagnosis_id),
            "(не указан)",
        )
        self._diagnosis_var = tk.StringVar(value=diag_label)
        ttk.Combobox(
            frm, textvariable=self._diagnosis_var, state="readonly",
            values=[lbl for lbl, _ in self._diagnoses], width=45,
        ).grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Жалобы:").grid(row=2, column=0, sticky="nw", pady=4)
        self._complaints_text = tk.Text(frm, width=45, height=4)
        self._complaints_text.grid(row=2, column=1, sticky="ew", pady=4)
        if self._initial_complaints:
            self._complaints_text.insert("1.0", self._initial_complaints)

        ttk.Label(frm, text="Заключение:").grid(row=3, column=0, sticky="nw", pady=4)
        self._conclusion_text = tk.Text(frm, width=45, height=6)
        self._conclusion_text.grid(row=3, column=1, sticky="ew", pady=4)
        if self._initial_conclusion:
            self._conclusion_text.insert("1.0", self._initial_conclusion)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right")

    def _save(self):
        dt_raw = self._dt_var.get().strip()
        try:
            visit_datetime = datetime.strptime(dt_raw, DATETIME_FORMAT)
        except ValueError:
            messagebox.showwarning(
                "Внимание",
                "Неверный формат даты. Ожидается YYYY-MM-DD HH:MM",
                parent=self,
            )
            return

        diag_label = self._diagnosis_var.get()
        diagnosis_id = next(
            (did for lbl, did in self._diagnoses if lbl == diag_label), None
        )
        if diagnosis_id == -1:
            diagnosis_id = None

        complaints = self._complaints_text.get("1.0", "end-1c").strip() or None
        conclusion_text = self._conclusion_text.get("1.0", "end-1c").strip() or None

        try:
            with Session() as session, session.begin():
                v = session.get(Visit, self._visit_id)
                if v is None:
                    raise ValueError("Приём не найден")
                v.visit_datetime = visit_datetime
                v.diagnosis_id = diagnosis_id
                v.complaints = complaints

                if conclusion_text:
                    if v.conclusion is not None:
                        v.conclusion.text = conclusion_text
                    else:
                        session.add(VetConclusion(visit_id=v.id, text=conclusion_text))
                else:
                    if v.conclusion is not None:
                        session.delete(v.conclusion)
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


# ------------------------------------------------------------
# Диалог создания приёма без записи (walk-in)
# ------------------------------------------------------------

class CreateVisitDialog(tk.Toplevel):
    def __init__(self, master, on_saved=None):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title("Приём — создание (без записи)")
        self.geometry("520x280")
        self.resizable(False, False)

        self._on_saved = on_saved

        try:
            with Session() as session:
                pets = (session.query(Pet)
                        .options(joinedload(Pet.owner))
                        .order_by(Pet.name).all())
                self._pets = [
                    (f"{p.name} — {p.owner.full_name}", p.id) for p in pets
                ]
                vets = session.query(Vet).order_by(Vet.full_name).all()
                self._vets = [(v.full_name, v.id) for v in vets]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить справочники:\n{e}",
                                 parent=master)
            self.destroy()
            return

        self._build()

    def _build(self):
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Питомец*:").grid(row=0, column=0, sticky="w", pady=4)
        self._pet_var = tk.StringVar()
        ttk.Combobox(
            frm, textvariable=self._pet_var, state="readonly",
            values=[lbl for lbl, _ in self._pets], width=55,
        ).grid(row=0, column=1, sticky="ew", pady=4)
        if self._pets:
            self._pet_var.set(self._pets[0][0])

        ttk.Label(frm, text="Ветеринар*:").grid(row=1, column=0, sticky="w", pady=4)
        self._vet_var = tk.StringVar()
        ttk.Combobox(
            frm, textvariable=self._vet_var, state="readonly",
            values=[lbl for lbl, _ in self._vets], width=55,
        ).grid(row=1, column=1, sticky="ew", pady=4)
        if self._vets:
            self._vet_var.set(self._vets[0][0])

        ttk.Label(frm, text="Дата и время*:").grid(row=2, column=0, sticky="w", pady=4)
        self._dt_var = tk.StringVar(value=datetime.now().strftime(DATETIME_FORMAT))
        ttk.Entry(frm, textvariable=self._dt_var, width=25).grid(
            row=2, column=1, sticky="w", pady=4)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Создать", command=self._save).pack(side="right")

    def _save(self):
        pet_id = next(
            (pid for lbl, pid in self._pets if lbl == self._pet_var.get()), None)
        vet_id = next(
            (vid for lbl, vid in self._vets if lbl == self._vet_var.get()), None)
        if pet_id is None:
            messagebox.showwarning("Внимание", "Выберите питомца", parent=self)
            return
        if vet_id is None:
            messagebox.showwarning("Внимание", "Выберите ветеринара", parent=self)
            return

        dt_raw = self._dt_var.get().strip()
        try:
            visit_datetime = datetime.strptime(dt_raw, DATETIME_FORMAT)
        except ValueError:
            messagebox.showwarning(
                "Внимание",
                "Неверный формат даты. Ожидается YYYY-MM-DD HH:MM",
                parent=self,
            )
            return

        try:
            # Транзакция: Visit + Receipt (у приёма всегда есть чек)
            with Session() as session, session.begin():
                visit = Visit(
                    appointment_id=None,
                    pet_id=pet_id,
                    vet_id=vet_id,
                    visit_datetime=visit_datetime,
                )
                session.add(visit)
                session.flush()
                session.add(Receipt(visit_id=visit.id))
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось создать приём:\n{e}", parent=self)
            return

        if self._on_saved:
            self._on_saved()
        master = self.master
        self.destroy()
        master.lift()
        master.focus_force()
