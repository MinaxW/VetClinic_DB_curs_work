import threading
import tkinter as tk
from tkinter import messagebox, ttk

from app.core.db import Session
from app.models.backup import BackupLog
from app.services.permissions import ADMIN_ONLY, require_role


class BackupWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.transient(master)
        self.title("Резервное копирование")
        self.geometry("900x500")

        self._build()
        self._refresh()

    def _build(self):
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        # Таблица + скроллбары
        table_frame = ttk.Frame(frm)
        table_frame.pack(fill="both", expand=True)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        cols = ("id", "started_at", "finished_at", "filename",
                "status", "size", "error")
        self._tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  selectmode="browse")
        for c, title, w in [
            ("id", "ID", 40),
            ("started_at", "Начало", 140),
            ("finished_at", "Конец", 140),
            ("filename", "Файл", 220),
            ("status", "Статус", 90),
            ("size", "Размер", 100),
            ("error", "Ошибка", 300),
        ]:
            self._tree.heading(c, text=title)
            self._tree.column(c, width=w, anchor="w")
        self._tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                            command=self._tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal",
                            command=self._tree.xview)
        hsb.grid(row=1, column=0, sticky="ew")
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Кнопки
        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(8, 0))
        self._run_btn = ttk.Button(btns, text="Создать копию сейчас",
                                   command=self._on_run_backup)
        self._run_btn.pack(side="left")
        ttk.Button(btns, text="Обновить", command=self._refresh).pack(side="left", padx=(8, 0))

        # Статус
        self._status_var = tk.StringVar(
            value="Резервное копирование запускается по расписанию (10:00) "
                  "или по кнопке «Создать копию сейчас».")
        ttk.Label(frm, textvariable=self._status_var,
                  foreground="gray").pack(fill="x", pady=(8, 0))

    def _refresh(self):
        self._tree.delete(*self._tree.get_children())
        try:
            with Session() as session:
                rows = (session.query(BackupLog)
                        .order_by(BackupLog.id.desc()).all())
                for r in rows:
                    started = r.started_at.strftime("%Y-%m-%d %H:%M:%S") if r.started_at else "—"
                    finished = r.finished_at.strftime("%Y-%m-%d %H:%M:%S") if r.finished_at else "—"
                    size = f"{r.size_bytes / 1024:.1f} КБ" if r.size_bytes else "—"
                    err = (r.error_text or "")[:80]
                    self._tree.insert("", "end", values=(
                        r.id, started, finished, r.filename,
                        r.status, size, err,
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить журнал", parent=self)

    @require_role(*ADMIN_ONLY)
    def _on_run_backup(self):
        self._run_btn.config(state="disabled")
        self._status_var.set("Выполняется резервное копирование…")

        def worker():
            import sys
            from pathlib import Path
            # Запускаем скрипт в отдельном процессе, чтобы не блокировать Tk
            import subprocess
            root = Path(__file__).resolve().parent.parent.parent.parent
            script = root / "scripts" / "run_backup.py"
            python = Path(sys.executable)
            try:
                result = subprocess.run(
                    [str(python), str(script)],
                    cwd=str(root),
                    capture_output=True, text=True, timeout=300,
                )
                rc = result.returncode
                out = (result.stdout or "").strip()
                err = (result.stderr or "").strip()
            except Exception as e:
                rc = -1
                out = ""
                err = str(e)

            # Возвращаемся в UI-поток
            self.after(0, lambda: self._on_backup_done(rc, out, err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_backup_done(self, rc: int, out: str, err: str):
        self._run_btn.config(state="normal")
        self._refresh()
        if rc == 0:
            self._status_var.set("Резервная копия создана и отправлена.")
            messagebox.showinfo("Готово", "Резервная копия создана и отправлена на сервер.",
                                 parent=self)
        else:
            self._status_var.set("Ошибка резервного копирования.")
            messagebox.showerror(
                "Ошибка",
                f"Резервное копирование завершилось с ошибкой (код {rc}).\n\n"
                f"{err or out}",
                parent=self,
            )
        self.lift(); self.focus_force()