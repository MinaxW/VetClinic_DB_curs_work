import tkinter as tk
from tkinter import messagebox, ttk

from app.core.db import Session
from app.core.user_session_state import current_user
from app.models.auth import User
from app.services.auth_service import hash_password, verify_password


class ChangePasswordDialog(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Смена пароля")
        self.geometry("360x220")
        self.resizable(False, False)
        self.grab_set()   # захватить мышь и клавиатуру

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        self.old_var = tk.StringVar()
        self.new_var = tk.StringVar()
        self.confirm_var = tk.StringVar()

        ttk.Label(frm, text="Текущий пароль:").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.old_var, show="*").grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Новый пароль:").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.new_var, show="*").grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Повторите новый:").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.confirm_var, show="*").grid(row=2, column=1, sticky="ew", pady=4)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Сохранить", command=self._on_save).pack(side="right")

    def _on_save(self) -> None:
        old = self.old_var.get()
        new = self.new_var.get()
        confirm = self.confirm_var.get()

        if not old or not new:
            messagebox.showwarning("Внимание", "Заполните все поля")
            return
        if new != confirm:
            messagebox.showwarning("Внимание", "Новый пароль и подтверждение не совпадают")
            return
        if len(new) < 8:
            messagebox.showwarning("Внимание", "Пароль должен быть не короче 8 символов")
            return
        if new == old:
            messagebox.showwarning("Внимание", "Новый пароль должен отличаться от текущего")
            return

        try:
            with Session() as session, session.begin():
                user = session.get(User, current_user.user_id)
                if user is None:
                    messagebox.showerror("Ошибка", "Пользователь не найден")
                    return
                if not verify_password(old, user.password_hash):
                    messagebox.showerror("Ошибка", "Текущий пароль введён неверно")
                    return
                user.password_hash = hash_password(new)
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось сменить пароль.")
            return

        messagebox.showinfo("Готово", "Пароль изменён")
        self.destroy()