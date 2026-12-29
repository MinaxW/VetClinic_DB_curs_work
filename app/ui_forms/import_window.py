import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.core.db import Session
from app.models.import_log import ImportLog
from app.services.import_service import (
    ImportResult, RejectedRow, validate_and_import,
)
from app.services.permissions import ADMIN_ONLY, require_role


class ImportWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.transient(master)
        self.title("Импорт данных из CSV")
        self.geometry("1000x620")
        self._build()
        self._refresh()

    def _build(self):
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(
            frm,
            text=("Формат CSV (разделитель «;», кодировка UTF-8, заголовок в первой строке).\n"
                  "Колонки: телефон_хозяина, фио_хозяина, email_хозяина, "
                  "адрес_хозяина, кличка, вид, порода, пол, возраст."),
            justify="left",
        ).pack(fill="x", pady=(0, 8))

        top = ttk.Frame(frm)
        top.pack(fill="x", pady=(0, 8))
        self._import_btn = ttk.Button(top, text="Загрузить из CSV",
                                       command=self._on_import)
        self._import_btn.pack(side="left")
        ttk.Button(top, text="Обновить", command=self._refresh).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="Открыть протокол", command=self._on_open_protocol).pack(
            side="left", padx=(8, 0))

        table_frame = ttk.Frame(frm)
        table_frame.pack(fill="both", expand=True)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        cols = ("id", "started_at", "filename", "status",
                "total", "imported", "rejected", "error")
        self._tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                   selectmode="browse")
        for c, title, w in [
            ("id", "ID", 40),
            ("started_at", "Начало", 140),
            ("filename", "Файл", 200),
            ("status", "Статус", 90),
            ("total", "Всего", 60),
            ("imported", "Загружено", 90),
            ("rejected", "Отклонено", 90),
            ("error", "Ошибка", 300),
        ]:
            self._tree.heading(c, text=title)
            self._tree.column(c, width=w, anchor="w")
        self._tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self._tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self._tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    def _refresh(self):
        self._tree.delete(*self._tree.get_children())
        try:
            with Session() as session:
                rows = (session.query(ImportLog)
                        .order_by(ImportLog.id.desc()).all())
                for r in rows:
                    started = (r.started_at.strftime("%Y-%m-%d %H:%M:%S")
                               if r.started_at else "—")
                    err = (r.error_text or "")[:80]
                    self._tree.insert("", "end", iid=str(r.id), values=(
                        r.id, started, r.filename, r.status,
                        r.total_rows, r.imported_rows, r.rejected_rows, err,
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить журнал", parent=self)

    def _selected_log_id(self) -> int | None:
        sel = self._tree.selection()
        if not sel:
            return None
        return int(sel[0])

    @require_role(*ADMIN_ONLY)
    def _on_open_protocol(self):
        log_id = self._selected_log_id()
        if log_id is None:
            messagebox.showwarning("Внимание", "Выберите запись в журнале", parent=self)
            return
        try:
            with Session() as session:
                log = session.get(ImportLog, log_id)
                if log is None:
                    return
                path = log.protocol_path
            if not path:
                messagebox.showinfo("Протокол",
                                     "Для этой загрузки протокол не создавался.",
                                     parent=self)
                return
            if not os.path.exists(path):
                messagebox.showwarning("Файл не найден",
                                        f"Протокол не найден: {path}", parent=self)
                return
            try:
                os.startfile(path)
            except Exception:
                messagebox.showinfo("Протокол", f"Файл протокола: {path}", parent=self)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e), parent=self)

    @require_role(*ADMIN_ONLY)
    def _on_import(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("CSV", "*.csv")])
        if not path:
            return

        self._import_btn.config(state="disabled")
        self.update_idletasks()
        try:
            result = validate_and_import(path)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Импорт завершился с ошибкой:\n{e}",
                                 parent=self)
            self._import_btn.config(state="normal")
            return
        self._import_btn.config(state="normal")
        self._refresh()

        self._show_result(result)
        self.lift()
        self.focus_force()

    def _show_result(self, result: ImportResult):
        if result.status == "failed":
            messagebox.showerror(
                "Ошибка импорта",
                f"Импорт не выполнен:\n{result.error_text or 'см. журнал'}",
                parent=self,
            )
            return

        if result.status == "partial":
            messagebox.showwarning(
                "Частичный импорт",
                f"Загружено: {result.imported_rows}\n"
                f"Отклонено: {result.rejected_rows}\n\n"
                f"Протокол: {result.protocol_path or '—'}",
                parent=self,
            )
        else:
            messagebox.showinfo("Готово",
                                 f"Загружено: {result.imported_rows}", parent=self)

        if result.rejected:
            RejectedDialog(self, result.rejected)


class RejectedDialog(tk.Toplevel):
    def __init__(self, master, rejected: list[RejectedRow]):
        super().__init__(master)
        self.transient(master)
        self.title(f"Отклонённые строки ({len(rejected)})")
        self.geometry("1000x420")

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        frame = ttk.Frame(frm)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        cols = ("row_number", "raw", "error")
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c, title, w in [
            ("row_number", "№ строки", 70),
            ("raw", "Сырые данные", 550),
            ("error", "Причина отклонения", 400),
        ]:
            tree.heading(c, text=title)
            tree.column(c, width=w, anchor="w")
        tree.grid(row=0, column=0, sticky="nsew")

        for r in rejected:
            tree.insert("", "end", values=(r.row_number, r.raw, r.error))

        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)