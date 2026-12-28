import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
from typing import Any, Callable, Optional

from app.services.permissions import has_role


@dataclass
class Column:
    key: str
    title: str
    getter: Callable[[Any], str]
    width: int = 120
    sortable: bool = True
    sort_key: Optional[str] = None   # если отличается от key

    def sort_field(self) -> Optional[str]:
        return self.sort_key if self.sort_key is not None else self.key


@dataclass
class Filter:
    key: str
    label: str
    values: list[tuple[str, Any]]
    width: int = 14


@dataclass
class Action:
    label: str
    callback: Callable[[list[Any]], None]
    requires_selection: bool = False
    roles: Optional[tuple[str, ...]] = None   # None — доступно всем
    confirm: Optional[str] = None


@dataclass
class QueryState:
    search: str
    filters: dict[str, Any]
    sort_key: Optional[str]
    sort_dir: str
    offset: int
    limit: int


class ListWindow(tk.Toplevel):
    def __init__(self, master, *,
                 title: str,
                 columns: list[Column],
                 fetch_page: Callable[[QueryState], tuple[list[Any], int]],
                 row_id: Callable[[Any], Any] = lambda x: x.id,
                 filters: Optional[list[Filter]] = None,
                 actions: Optional[list[Action]] = None,
                 page_size: int = 100,
                 default_sort: tuple[str, str] = ("id", "asc")):
        super().__init__(master)
        self.transient(master)
        self.title(title)
        self.geometry("1100x650")

        self.page_size = page_size
        self._columns = columns
        self._fetch_page = fetch_page
        self._row_id = row_id
        self._filters_def = filters or []
        self._actions_def = actions or []

        self._search_var = tk.StringVar()
        self._filter_vars: dict[str, tk.StringVar] = {}
        self._sort_key: str = default_sort[0]
        self._sort_dir: str = default_sort[1]
        self._default_sort: tuple[str, str] = default_sort
        self._current_page: int = 1
        self._total_count: int = 0
        self._rows_by_iid: dict[str, Any] = {}

        self._build()
        self._reload(reset_page=True)

    # ---------- UI ----------

    def _build(self) -> None:
        outer = ttk.Frame(self, padding=10)
        outer.pack(fill="both", expand=True)

        # Верхняя панель: поиск + фильтры
        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Поиск:").pack(side="left")
        entry = ttk.Entry(top, textvariable=self._search_var, width=30)
        entry.pack(side="left", padx=(4, 12))
        entry.bind("<Return>", lambda e: self._reload(reset_page=True))

        for f in self._filters_def:
            ttk.Label(top, text=f"{f.label}:").pack(side="left", padx=(8, 0))
            var = tk.StringVar(value=f.values[0][0])
            self._filter_vars[f.key] = var
            cb = ttk.Combobox(
                top, textvariable=var, state="readonly", width=f.width,
                values=[label for label, _ in f.values],
            )
            cb.pack(side="left", padx=(4, 8))
            cb.bind("<<ComboboxSelected>>", lambda e: self._reload(reset_page=True))

        ttk.Button(top, text="Найти",
                   command=lambda: self._reload(reset_page=True)).pack(side="left")
        ttk.Button(top, text="Сброс", command=self._on_reset).pack(side="left", padx=(4, 0))

        # Таблица + скроллбары
        table_frame = ttk.Frame(outer)
        table_frame.pack(fill="both", expand=True)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        col_keys = [c.key for c in self._columns]
        self._tree = ttk.Treeview(
            table_frame, columns=col_keys, show="headings", selectmode="browse",
        )
        for c in self._columns:
            self._tree.heading(c.key, text=c.title,
                               command=lambda col=c: self._on_sort(col))
            self._tree.column(c.key, width=c.width, anchor="w")
        self._tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self._tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self._tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Нижняя панель: постраничный вывод + кнопки действий
        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(8, 0))

        self._page_label = ttk.Label(bottom, text="")
        self._page_label.pack(side="left")

        ttk.Button(bottom, text="<", width=4,
                   command=lambda: self._go_page(self._current_page - 1)
                   ).pack(side="left", padx=(12, 0))
        ttk.Button(bottom, text=">", width=4,
                   command=lambda: self._go_page(self._current_page + 1)
                   ).pack(side="left", padx=(4, 0))
        ttk.Button(bottom, text="Обновить",
                   command=lambda: self._reload(reset_page=False)
                   ).pack(side="left", padx=(8, 0))

        for act in reversed(self._actions_def):
            if act.roles is not None and not has_role(*act.roles):
                continue
            ttk.Button(bottom, text=act.label,
                       command=lambda a=act: self._on_action(a)
                       ).pack(side="right", padx=(4, 0))

    # ---------- Запрос ----------

    def _build_query(self) -> QueryState:
        filters: dict[str, Any] = {}
        for f in self._filters_def:
            label = self._filter_vars[f.key].get()
            value = next((v for lbl, v in f.values if lbl == label), None)
            filters[f.key] = value

        return QueryState(
            search=self._search_var.get().strip(),
            filters=filters,
            sort_key=self._sort_key,
            sort_dir=self._sort_dir,
            offset=(self._current_page - 1) * self.page_size,
            limit=self.page_size,
        )

    # ---------- Загрузка ----------

    def _reload(self, *, reset_page: bool) -> None:
        if reset_page:
            self._current_page = 1

        try:
            rows, total = self._fetch_page(self._build_query())
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить список",
                                 parent=self)
            return

        self._total_count = total

        # Если страница оказалась пустой (после фильтрации) — на предыдущую
        if not rows and self._current_page > 1:
            self._current_page -= 1
            self._reload(reset_page=False)
            return

        self._tree.delete(*self._tree.get_children())
        self._rows_by_iid.clear()

        for row in rows:
            iid = str(self._row_id(row))
            values = tuple(c.getter(row) for c in self._columns)
            self._tree.insert("", "end", iid=iid, values=values)
            self._rows_by_iid[iid] = row

        pages = max(1, (total + self.page_size - 1) // self.page_size)
        self._page_label.config(
            text=f"Страница {self._current_page} из {pages} (всего {total})"
        )

        for c in self._columns:
            arrow = ""
            if c.sort_field() == self._sort_key:
                arrow = " ▲" if self._sort_dir == "asc" else " ▼"
            self._tree.heading(c.key, text=c.title + arrow)

    def _go_page(self, page: int) -> None:
        pages = max(1, (self._total_count + self.page_size - 1) // self.page_size)
        if 1 <= page <= pages:
            self._current_page = page
            self._reload(reset_page=False)

    def _on_sort(self, column: Column) -> None:
        if not column.sortable:
            return
        field = column.sort_field()
        if self._sort_key == field:
            self._sort_dir = "desc" if self._sort_dir == "asc" else "asc"
        else:
            self._sort_key = field
            self._sort_dir = "asc"
        self._reload(reset_page=False)

    def _on_reset(self) -> None:
        self._search_var.set("")
        for f in self._filters_def:
            self._filter_vars[f.key].set(f.values[0][0])
        self._sort_key = self._default_sort[0]
        self._sort_dir = self._default_sort[1]
        self._reload(reset_page=True)

    # ---------- Действия ----------

    def _selected_rows(self) -> list[Any]:
        sel = self._tree.selection()
        return [self._rows_by_iid[iid] for iid in sel if iid in self._rows_by_iid]

    def _on_action(self, act: Action) -> None:
        rows = self._selected_rows()
        if act.requires_selection and not rows:
            messagebox.showwarning("Внимание", "Выберите строку", parent=self)
            return

        if act.confirm and not messagebox.askokcancel(
            "Подтверждение", act.confirm, parent=self
        ):
            return

        try:
            act.callback(rows)
        except ValueError as e:
            # ожидаемые ошибки бизнес-логики
            messagebox.showwarning("Внимание", str(e), parent=self)
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось выполнить действие",
                                 parent=self)

        self._reload(reset_page=False)
        self.lift()
        self.focus_force()