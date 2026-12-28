from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from sqlalchemy.orm import joinedload

from app.core.db import Session
from app.models.enums import MedicineStatus, ServiceStatus
from app.models.sales import Receipt, ReceiptItem
from app.models.medicine import Medicine
from app.models.service import Service


class ReceiptWindow(tk.Toplevel):
    def __init__(self, master, visit_id: int):
        super().__init__(master)
        self.transient(master)
        self.title(f"Чек по приёму #{visit_id}")
        self.geometry("800x500")

        self._visit_id = visit_id
        self._receipt_id: int | None = None
        self._items_by_iid: dict[str, ReceiptItem] = {}

        self._build()
        self._load_receipt()
        self._refresh()

    def _build(self):
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)

        cols = ("target", "quantity", "price", "sum")
        self._tree = ttk.Treeview(frm, columns=cols, show="headings", selectmode="browse")
        for c, title, w in [
            ("target", "Позиция", 300),
            ("quantity", "Кол-во", 80),
            ("price", "Цена", 100),
            ("sum", "Сумма", 100),
        ]:
            self._tree.heading(c, text=title)
            self._tree.column(c, width=w, anchor="w")
        self._tree.pack(fill="both", expand=True)

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Добавить позицию",
                   command=self._add_item).pack(side="left")
        ttk.Button(btns, text="Редактировать",
                   command=self._edit_item).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Удалить",
                   command=self._delete_item).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Закрыть",
                   command=self.destroy).pack(side="right")

    def _load_receipt(self):
        try:
            with Session() as session:
                r = session.query(Receipt).filter(
                    Receipt.visit_id == self._visit_id).first()
                if r is None:
                    messagebox.showwarning(
                        "Внимание",
                        "У приёма нет чека. Неожиданное поведение — обратитесь к администратору",
                        parent=self,
                    )
                    self.destroy()
                    return
                self._receipt_id = r.id
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить чек", parent=self)
            self.destroy()

    def _refresh(self):
        if self._receipt_id is None:
            return
        self._tree.delete(*self._tree.get_children())
        self._items_by_iid.clear()
        try:
            with Session() as session:
                items = (session.query(ReceiptItem)
                         .options(
                             joinedload(ReceiptItem.service),
                             joinedload(ReceiptItem.medicine),
                         )
                         .filter(ReceiptItem.receipt_id == self._receipt_id)
                         .order_by(ReceiptItem.id).all())
                for it in items:
                    if it.service:
                        target = it.service.name
                    elif it.medicine:
                        target = it.medicine.name
                    else:
                        target = "—"
                    total = it.quantity * it.price
                    self._tree.insert("", "end", iid=str(it.id), values=(
                        target, it.quantity,
                        f"{it.price:.2f}", f"{total:.2f}",
                    ))
                    self._items_by_iid[str(it.id)] = it
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить позиции", parent=self)

    def _selected_item(self) -> ReceiptItem | None:
        sel = self._tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите позицию", parent=self)
            return None
        return self._items_by_iid.get(sel[0])

    def _add_item(self):
        ReceiptItemDialog(self, receipt_id=self._receipt_id,
                          on_saved=self._refresh)

    def _edit_item(self):
        item = self._selected_item()
        if item is None:
            return
        ReceiptItemDialog(self, receipt_id=self._receipt_id,
                          item=item, on_saved=self._refresh)

    def _delete_item(self):
        item = self._selected_item()
        if item is None:
            return
        target_name = (item.service.name if item.service
                       else item.medicine.name if item.medicine else "—")
        if not messagebox.askokcancel(
            "Подтверждение", f"Удалить позицию «{target_name}»?", parent=self
        ):
            return
        try:
            with Session() as session, session.begin():
                it = session.get(ReceiptItem, item.id)
                if it is not None:
                    session.delete(it)
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось удалить", parent=self)
            return
        self._refresh()


class ReceiptItemDialog(tk.Toplevel):
    def __init__(self, master, receipt_id: int,
                 item: ReceiptItem | None = None, on_saved=None):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title("Позиция чека — редактирование" if item
                   else "Позиция чека — добавление")
        self.geometry("480x320")
        self.resizable(False, False)

        self._receipt_id = receipt_id
        self._item = item
        self._on_saved = on_saved

        # Только доступные услуги и лекарства
        try:
            with Session() as session:
                svcs = (session.query(Service)
                        .filter(Service.status == ServiceStatus.ACTIVE.value)
                        .order_by(Service.name).all())
                self._services = [
                    (f"{s.name} ({s.price:.2f})", s.id, s.price) for s in svcs
                ]
                meds = (session.query(Medicine)
                        .filter(Medicine.status == MedicineStatus.IN_STOCK.value)
                        .order_by(Medicine.name).all())
                self._medicines = [
                    (f"{m.name} ({m.price:.2f})", m.id, m.price) for m in meds
                ]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить справочники",
                                 parent=master)
            self.destroy()
            return

        self._build()

    def _build(self):
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Тип*:").grid(row=0, column=0, sticky="w", pady=4)
        self._type_var = tk.StringVar(value="service")
        type_frm = ttk.Frame(frm)
        type_frm.grid(row=0, column=1, sticky="w", pady=4)
        ttk.Radiobutton(type_frm, text="Услуга", variable=self._type_var,
                        value="service",
                        command=self._on_type_change).pack(side="left")
        ttk.Radiobutton(type_frm, text="Лекарство", variable=self._type_var,
                        value="medicine",
                        command=self._on_type_change).pack(side="left", padx=(8, 0))

        ttk.Label(frm, text="Позиция*:").grid(row=1, column=0, sticky="w", pady=4)
        self._target_var = tk.StringVar()
        self._target_combo = ttk.Combobox(
            frm, textvariable=self._target_var, state="readonly", width=45,
        )
        self._target_combo.grid(row=1, column=1, sticky="ew", pady=4)
        self._target_combo.bind("<<ComboboxSelected>>",
                                 lambda e: self._update_price())

        ttk.Label(frm, text="Количество*:").grid(row=2, column=0, sticky="w", pady=4)
        self._qty_var = tk.StringVar(value="1")
        ttk.Entry(frm, textvariable=self._qty_var, width=10).grid(
            row=2, column=1, sticky="w", pady=4)

        ttk.Label(frm, text="Цена:").grid(row=3, column=0, sticky="w", pady=4)
        self._price_var = tk.StringVar(value="—")
        ttk.Label(frm, textvariable=self._price_var).grid(
            row=3, column=1, sticky="w", pady=4)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right")

        # Заполнение при редактировании
        if self._item is not None:
            if self._item.service_id is not None:
                self._type_var.set("service")
                self._on_type_change()
                svc = next((s for s in self._services
                            if s[1] == self._item.service_id), None)
                if svc:
                    self._target_var.set(svc[0])
            else:
                self._type_var.set("medicine")
                self._on_type_change()
                med = next((m for m in self._medicines
                            if m[1] == self._item.medicine_id), None)
                if med:
                    self._target_var.set(med[0])
            self._qty_var.set(str(self._item.quantity))
            self._update_price()
        else:
            self._on_type_change()

    def _on_type_change(self):
        if self._type_var.get() == "service":
            self._target_combo["values"] = [lbl for lbl, _, _ in self._services]
            if self._services:
                self._target_var.set(self._services[0][0])
        else:
            self._target_combo["values"] = [lbl for lbl, _, _ in self._medicines]
            if self._medicines:
                self._target_var.set(self._medicines[0][0])
        self._update_price()

    def _current_target(self):
        if self._type_var.get() == "service":
            return next((s for s in self._services
                         if s[0] == self._target_var.get()), None)
        return next((m for m in self._medicines
                     if m[0] == self._target_var.get()), None)

    def _update_price(self):
        t = self._current_target()
        self._price_var.set(f"{t[2]:.2f}" if t else "—")

    def _save(self):
        target = self._current_target()
        if target is None:
            messagebox.showwarning("Внимание", "Выберите позицию", parent=self)
            return

        try:
            qty = int(self._qty_var.get().strip())
        except ValueError:
            messagebox.showwarning("Внимание",
                                   "Количество — целое число", parent=self)
            return
        if qty <= 0:
            messagebox.showwarning("Внимание",
                                   "Количество должно быть > 0", parent=self)
            return

        target_id, price = target[1], target[2]
        is_service = self._type_var.get() == "service"

        try:
            with Session() as session, session.begin():
                if self._item is None:
                    session.add(ReceiptItem(
                        receipt_id=self._receipt_id,
                        quantity=qty,
                        price=price,
                        service_id=target_id if is_service else None,
                        medicine_id=None if is_service else target_id,
                    ))
                else:
                    it = session.get(ReceiptItem, self._item.id)
                    if it is None:
                        raise ValueError("Позиция не найдена")
                    it.quantity = qty
                    it.price = price
                    it.service_id = target_id if is_service else None
                    it.medicine_id = None if is_service else target_id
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


def show_receipt(master, visit_id: int) -> None:
    ReceiptWindow(master, visit_id)