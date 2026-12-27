import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
from typing import Any, Callable, Optional

from sqlalchemy.exc import IntegrityError


@dataclass
class FieldDef:
    key: str
    label: str
    kind: str = "entry" # "entry" | "combobox" | "checkbox" | "text"
    required: bool = False
    values: Optional[list[tuple[str, Any]]] = None  # для combobox
    width: int = 30
    validator: Optional[Callable[[Any], Optional[str]]] = None
    multiple: bool = False  # для listbox: можно выбрать несколько
    height: int = 6  # для listbox/text


class FormDialog(tk.Toplevel):
    def __init__(self, master, *,
                 title: str,
                 fields: list[FieldDef],
                 on_save: Callable[[dict[str, Any]], None],
                 initial: Optional[dict[str, Any]] = None,
                 save_label: str = "Сохранить"):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title(title)
        self.resizable(False, False)

        self._fields = fields
        self._on_save = on_save
        self._initial = initial or {}

        self.widgets: dict[str, tk.Widget] = {}
        self._vars: dict[str, tk.Variable] = {}
        self._combo_maps: dict[str, dict[str, Any]] = {}

        self._build(save_label)

    def _build(self, save_label: str) -> None:
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        row = 0
        for fd in self._fields:
            lbl = f"{fd.label}{'*' if fd.required else ''}:"
            ttk.Label(frm, text=lbl).grid(
                row=row, column=0,
                sticky="w" if fd.kind != "text" else "nw",
                pady=4, padx=(0, 8),
            )

            if fd.kind == "entry":
                init_val = self._initial.get(fd.key)
                var = tk.StringVar(value="" if init_val is None else str(init_val))
                widget = ttk.Entry(frm, textvariable=var, width=fd.width)
                widget.grid(row=row, column=1, sticky="ew", pady=4)
                self._vars[fd.key] = var
                self.widgets[fd.key] = widget

            elif fd.kind == "combobox":
                values = fd.values or []
                labels = [lbl for lbl, _ in values]
                self._combo_maps[fd.key] = {lbl: val for lbl, val in values}

                init_val = self._initial.get(fd.key)
                init_label = next(
                    (lbl for lbl, val in values if val == init_val),
                    labels[0] if labels else "",
                )
                var = tk.StringVar(value=init_label)
                widget = ttk.Combobox(
                    frm, textvariable=var, state="readonly",
                    values=labels, width=fd.width - 2,
                )
                widget.grid(row=row, column=1, sticky="ew", pady=4)
                self._vars[fd.key] = var
                self.widgets[fd.key] = widget

            elif fd.kind == "checkbox":
                var = tk.BooleanVar(value=bool(self._initial.get(fd.key, False)))
                widget = ttk.Checkbutton(frm, variable=var)
                widget.grid(row=row, column=1, sticky="w", pady=4)
                self._vars[fd.key] = var
                self.widgets[fd.key] = widget

            elif fd.kind == "text":
                widget = tk.Text(frm, width=fd.width, height=5)
                widget.grid(row=row, column=1, sticky="ew", pady=4)
                init_val = self._initial.get(fd.key)
                if init_val:
                    widget.insert("1.0", str(init_val))
                self.widgets[fd.key] = widget

            elif fd.kind == "listbox":
                values = fd.values or []
                # Listbox со скроллом
                lb_frame = ttk.Frame(frm)
                lb_frame.grid(row=row, column=1, sticky="ew", pady=4)

                lb = tk.Listbox(
                    lb_frame, height=fd.height, width=fd.width,
                    selectmode="extended" if fd.multiple else "browse",
                    exportselection=False,
                )
                lb.pack(side="left", fill="both", expand=True)
                sb = ttk.Scrollbar(lb_frame, orient="vertical", command=lb.yview)
                sb.pack(side="right", fill="y")
                lb.configure(yscrollcommand=sb.set)

                # Запоминаем соответствие «индекс -> value»
                idx_to_value: list[Any] = []
                init_ids = set(self._initial.get(fd.key) or [])
                for i, (label, val) in enumerate(values):
                    lb.insert("end", label)
                    idx_to_value.append(val)
                    if val in init_ids:
                        lb.selection_set(i)

                self._combo_maps[fd.key] = idx_to_value
                self.widgets[fd.key] = lb

            row += 1

        btns = ttk.Frame(frm)
        btns.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text=save_label,
                   command=self._on_save_click).pack(side="right")

    def _collect(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for fd in self._fields:
            if fd.kind == "entry":
                val = self._vars[fd.key].get()
                result[fd.key] = val if val != "" else None
            elif fd.kind == "combobox":
                label = self._vars[fd.key].get()
                result[fd.key] = self._combo_maps[fd.key].get(label)
            elif fd.kind == "checkbox":
                result[fd.key] = bool(self._vars[fd.key].get())
            elif fd.kind == "text":
                text = self.widgets[fd.key].get("1.0", "end-1c").strip()
                result[fd.key] = text or None
            elif fd.kind == "listbox":
                lb: tk.Listbox = self.widgets[fd.key]
                indices = lb.curselection()
                mapping = self._combo_maps[fd.key]
                result[fd.key] = [mapping[i] for i in indices]
        return result

    def _on_save_click(self) -> None:
        values = self._collect()

        for fd in self._fields:
            if fd.required and (
                    values[fd.key] is None
                    or values[fd.key] == ""
                    or (isinstance(values[fd.key], list) and not values[fd.key])
            ):
                messagebox.showwarning("Внимание", f"Заполните поле «{fd.label}»", parent=self)
                return

        for fd in self._fields:
            if fd.validator:
                err = fd.validator(values[fd.key])
                if err:
                    messagebox.showwarning("Внимание", err, parent=self)
                    return

        try:
            self._on_save(values)
        except ValueError as e:
            messagebox.showwarning("Проверьте ввод", str(e), parent=self)
            return
        except IntegrityError as e:
            messagebox.showerror(
                "Ошибка целостности",
                _format_integrity_error(e),
                parent=self,
            )
            return
        except Exception as e:
            messagebox.showerror(
                "Ошибка БД", f"Не удалось сохранить", parent=self
            )
            return

        master = self.master
        self.destroy()
        master.lift()
        master.focus_force()


# Преобразует IntegrityError в понятное сообщение.
def _format_integrity_error(e: IntegrityError) -> str:
    orig = str(getattr(e, "orig", e))
    lower = orig.lower()
    if "unique" in lower or "duplicate key" in lower or "уникальности":
        return "Запись с такими данными уже существует."
    if "restrict" in lower:
        return "Запись имеет связанные записи, её нельзя удалить."
    if "check" in lower:
        return "Данные не прошли проверку ограничений."
    return f"Нарушено ограничение БД:\n{orig}"