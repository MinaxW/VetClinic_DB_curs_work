from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk, filedialog

from app.core.db import Session
from app.core.user_session_state import current_user
from app.models.enums import ROLE_LABELS
from app.services.export_service import export_csv, export_xlsx
from app.services.reports_service import ReportDef, available_reports

DATE_FMT = "%Y-%m-%d"


class ReportsWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.transient(master)
        self.title("Отчёты")
        self.geometry("1000x650")

        self._reports: list[ReportDef] = available_reports(current_user.role_name)
        if not self._reports:
            messagebox.showwarning("Внимание",
                                   "Нет доступных отчётов для вашей роли.",
                                   parent=master)
            self.destroy()
            return

        self._current_report: ReportDef | None = None
        self._last_headers: list[str] = []
        self._last_rows: list[tuple] = []
        self._last_params_text: str = ""

        self._build()
        self._on_report_change()

    def _build(self) -> None:
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        # Выбор отчёта
        top = ttk.Frame(frm)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Отчёт:").pack(side="left")
        self._report_var = tk.StringVar()
        self._report_combo = ttk.Combobox(
            top, textvariable=self._report_var, state="readonly",
            values=[r.title for r in self._reports], width=55,
        )
        self._report_combo.pack(side="left", padx=(4, 0))
        self._report_combo.bind("<<ComboboxSelected>>",
                                 lambda e: self._on_report_change())
        self._report_var.set(self._reports[0].title)

        # Параметры
        params = ttk.Frame(frm)
        params.pack(fill="x", pady=(0, 8))

        today = date.today()
        default_from = today - timedelta(days=30)

        ttk.Label(params, text="С:").pack(side="left")
        self._date_from_var = tk.StringVar(value=default_from.strftime(DATE_FMT))
        ttk.Entry(params, textvariable=self._date_from_var, width=12).pack(
            side="left", padx=(4, 12))

        ttk.Label(params, text="По:").pack(side="left")
        self._date_to_var = tk.StringVar(value=today.strftime(DATE_FMT))
        ttk.Entry(params, textvariable=self._date_to_var, width=12).pack(
            side="left", padx=(4, 12))

        # Frame с "Топ N" — показывается только для отчётов с uses_top_n=True
        self._top_n_frame = ttk.Frame(params)
        ttk.Label(self._top_n_frame, text="Топ N:").pack(side="left")
        self._top_n_var = tk.StringVar(value="10")
        ttk.Entry(self._top_n_frame, textvariable=self._top_n_var, width=6).pack(
            side="left", padx=(4, 0))

        ttk.Button(params, text="Сформировать",
                   command=self._on_build).pack(side="left")

        # Кнопки экспорта (изначально выключены)
        self._export_csv_btn = ttk.Button(params, text="Экспорт CSV",
                                          command=self._export_csv,
                                          state="disabled")
        self._export_csv_btn.pack(side="right", padx=(4, 0))
        self._export_xlsx_btn = ttk.Button(params, text="Экспорт XLSX",
                                           command=self._export_xlsx,
                                           state="disabled")
        self._export_xlsx_btn.pack(side="right")

        # Отслеживаем изменение параметров — сбрасываем результат при изменении
        self._date_from_var.trace_add("write",
                                      lambda *a: self._reset_result())
        self._date_to_var.trace_add("write",
                                    lambda *a: self.__reset_result)
        self._top_n_var.trace_add("write",
                                  lambda *a: self.__reset_result)

        # Таблица
        table_frame = ttk.Frame(frm)
        table_frame.pack(fill="both", expand=True)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self._tree = ttk.Treeview(table_frame, show="headings")
        self._tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                            command=self._tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal",
                            command=self._tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self._status_var = tk.StringVar(
            value="Выберите параметры и нажмите «Сформировать».")
        ttk.Label(frm, textvariable=self._status_var,
                  foreground="gray").pack(fill="x", pady=(8, 0))

    # Сбросить результаты и заблокировать экспорт
    def _reset_result(self) -> None:
        self._last_headers = []
        self._last_rows = []
        self._last_params_text = ""
        self._tree.delete(*self._tree.get_children())
        if self._tree["columns"]:
            self._tree["columns"] = ()
        self._export_csv_btn.config(state="disabled")
        self._export_xlsx_btn.config(state="disabled")

    def _on_report_change(self) -> None:
        title = self._report_var.get()
        self._current_report = next(
            (r for r in self._reports if r.title == title), None)

        if self._current_report is None:
            return

        # Показать/скрыть поле "Топ N"
        if self._current_report.uses_top_n:
            self._top_n_var.set(str(self._current_report.default_top_n))
            self._top_n_frame.pack(side="left", padx=(4, 12))
        else:
            self._top_n_frame.pack_forget()

        # Сброс результатов
        self._tree.delete(*self._tree.get_children())
        if self._tree["columns"]:
            self._tree["columns"] = ()
        for c in list(self._tree["columns"]):
            self._tree.heading(c, text="")

    def _parse_params(self) -> tuple[date, date, int] | None:
        try:
            d_from = date.fromisoformat(self._date_from_var.get().strip())
            d_to = date.fromisoformat(self._date_to_var.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Внимание", "Неверный формат даты. Ожидается YYYY-MM-DD",
                parent=self)
            return None
        if d_from > d_to:
            messagebox.showwarning(
                "Внимание",
                "Дата начала не может быть позже даты окончания",
                parent=self)
            return None

        top_n = 10
        if self._current_report and self._current_report.uses_top_n:
            try:
                top_n = int(self._top_n_var.get().strip())
            except ValueError:
                messagebox.showwarning(
                    "Внимание", "Топ N — целое число", parent=self)
                return None
            if top_n < 1:
                messagebox.showwarning(
                    "Внимание", "Топ N должен быть ≥ 1", parent=self)
                return None

        return d_from, d_to, top_n

    def _on_build(self) -> None:
        if self._current_report is None:
            return
        parsed = self._parse_params()
        if parsed is None:
            return
        d_from, d_to, top_n = parsed

        try:
            with Session() as session:
                if self._current_report.uses_top_n:
                    headers, rows = self._current_report.function(
                        session, d_from, d_to, top_n=top_n)
                else:
                    headers, rows = self._current_report.function(
                        session, d_from, d_to)
        except Exception as e:
            messagebox.showerror(
                "Ошибка БД",
                f"Не удалось выполнить запрос", parent=self)
            return

        self._last_headers = headers
        self._last_rows = rows
        self._last_params_text = (
            f"с {d_from.isoformat()} по {d_to.isoformat()}"
            + (f", топ {top_n}" if self._current_report.uses_top_n else "")
        )

        self._render_table(headers, rows)
        self._export_csv_btn.config(state="normal")
        self._export_xlsx_btn.config(state="normal")


    def _render_table(self, headers: list[str], rows: list[tuple]) -> None:
        self._tree.delete(*self._tree.get_children())
        self._tree["columns"] = tuple(f"c{i}" for i in range(len(headers)))
        for i, h in enumerate(headers):
            self._tree.heading(f"c{i}", text=h)
            self._tree.column(f"c{i}", width=200, anchor="w")
        for row in rows:
            values = tuple(
                f"{v:.2f}" if hasattr(v, "quantize") else
                ("" if v is None else str(v))
                for v in row
            )
            self._tree.insert("", "end", values=values)

    # Экспорт
    def _make_user_label(self) -> str:
        role_label = ROLE_LABELS.get(current_user.role_name or "",
                                     current_user.role_name or "")
        return f"{current_user.login} ({role_label})"

    def _export_csv(self) -> None:
        if not self._last_headers or self._current_report is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"{self._current_report.title}.csv",
        )
        if not path:
            return
        try:
            export_csv(
                path=path,
                report_title=self._current_report.title,
                params_text=self._last_params_text,
                user_label=self._make_user_label(),
                headers=self._last_headers,
                rows=self._last_rows,
            )
        except Exception as e:
            messagebox.showerror("Ошибка",
                                 f"Не удалось сохранить CSV:", parent=self)
            return
        messagebox.showinfo("Готово", f"Файл сохранён:\n{path}", parent=self)

    def _export_xlsx(self) -> None:
        if not self._last_headers or self._current_report is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=f"{self._current_report.title}.xlsx",
        )
        if not path:
            return
        try:
            export_xlsx(
                path=path,
                report_title=self._current_report.title,
                params_text=self._last_params_text,
                user_label=self._make_user_label(),
                headers=self._last_headers,
                rows=self._last_rows,
            )
        except Exception as e:
            messagebox.showerror("Ошибка",
                                 f"Не удалось сохранить XLSX", parent=self)
            return
        messagebox.showinfo("Готово", f"Файл сохранён:\n{path}", parent=self)