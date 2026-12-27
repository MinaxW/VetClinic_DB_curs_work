import tkinter as tk
from tkinter import messagebox, ttk

from app.core.db import Session
from app.core.user_session_state import current_user
from app.services.auth_service import authenticate
from app.models.enums import RoleName
from app.models.vet import Vet


class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Вход в систему — Ветклиника")
        self.geometry("360x200")
        self.resizable(False, False)
        self.result: bool = False   # True — вход

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build(self) -> None:
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Логин:").grid(row=0, column=0, sticky="w", pady=4)
        self.login_var = tk.StringVar()
        entry_login = ttk.Entry(frm, textvariable=self.login_var)
        entry_login.grid(row=0, column=1, sticky="ew", pady=4)
        entry_login.focus()

        ttk.Label(frm, text="Пароль:").grid(row=1, column=0, sticky="w", pady=4)
        self.password_var = tk.StringVar()
        entry_pwd = ttk.Entry(frm, textvariable=self.password_var, show="*")
        entry_pwd.grid(row=1, column=1, sticky="ew", pady=4)
        entry_pwd.bind("<Return>", lambda e: self._on_login())

        btn = ttk.Button(frm, text="Войти", command=self._on_login)
        btn.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))

    def _on_login(self) -> None:
        login = self.login_var.get().strip()
        password = self.password_var.get()

        if not login or not password:
            messagebox.showwarning("Внимание", "Введите логин и пароль")
            return

        try:
            with Session() as session:
                user, error = authenticate(session, login, password)
                if user is None:
                    messagebox.showerror("Ошибка входа", error or "Не удалось войти")
                    self.password_var.set("")
                    return

                user_id, user_login, role_name = user.id, user.login, user.role.name
                vet_id = None
                if role_name == RoleName.VET.value:
                    vet = session.query(Vet).filter(Vet.user_id == user.id).first()
                    if vet is not None:
                        vet_id = vet.id
        except Exception as e:
            messagebox.showerror(
                "Ошибка БД",
                "Не удалось подключиться к базе данных.\n"
                "Проверьте, что сервер БД запущен, или обратитесь к администратору."
            )
            return

        current_user.set(user_id, user_login, role_name, vet_id)
        self.result = True
        self.destroy()

    def _on_close(self) -> None:
        self.result = False
        self.destroy()


# Открывает окно входа; возвращает True, если вход успешен.
def show_login() -> bool:
    win = LoginWindow()
    win.mainloop()
    return win.result