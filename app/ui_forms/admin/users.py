import tkinter as tk
from tkinter import messagebox, ttk

from app.core.db import Session
from app.core.user_session_state import current_user
from app.models.vet import Vet
from app.models.enums import ROLE_LABELS, RoleName
from app.models.auth import Role, User
from app.services.auth_service import hash_password
from app.services.permissions import ADMIN_ONLY, require_role
from app.models.enums import RoleName


# Вспомогательная функция: русская подпись -> имя роли в приложении
def _label_to_role_name(label: str) -> str | None:
    for name, text in ROLE_LABELS.items():
        if text == label:
            return name
    return None

# Имя роли в приложении -> русская подпись
def _role_to_labels() -> list[str]:
    return [ROLE_LABELS[r.value] for r in RoleName]


# Окно списка пользователей
class UsersWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Управление пользователями")
        self.geometry("750x500")

        self._build()
        self._refresh()

    def _build(self) -> None:
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        cols = ("id", "login", "role", "active")
        self.tree = ttk.Treeview(frm, columns=cols, show="headings", selectmode="browse")
        for c, title, width in [
            ("id", "ID", 50),
            ("login", "Логин", 180),
            ("role", "Роль", 150),
            ("active", "Активен", 100),
        ]:
            self.tree.heading(c, text=title)
            self.tree.column(c, width=width, anchor="w")
        self.tree.pack(fill="both", expand=True)

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Добавить", command=self._add_user).pack(side="left")
        ttk.Button(btns, text="Блокировать / Разблокировать",
                   command=self._toggle_active).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Обновить", command=self._refresh).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Закрыть", command=self.destroy).pack(side="right")

    def _refresh(self) -> None:
        for i in self.tree.get_children():
            self.tree.delete(i)
        try:
            with Session() as session:
                rows = session.query(User).order_by(User.login).all()
                for u in rows:
                    role_label = ROLE_LABELS.get(u.role.name, u.role.name)
                    self.tree.insert("", "end", iid=str(u.id), values=(
                        u.id, u.login, role_label, "да" if u.is_active else "нет"
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось загрузить пользователей",
                                 parent=self)


    @require_role(*ADMIN_ONLY)
    def _add_user(self) -> None:
        AddUserDialog(self, on_success=self._refresh)

    @require_role(*ADMIN_ONLY)
    def _toggle_active(self) -> None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите пользователя",
                                   parent=self)

        user_id = int(sel[0]) if sel else None
        if user_id is None:
            return

        if user_id == current_user.user_id:
            messagebox.showerror("Ошибка", "Нельзя заблокировать самого себя",
                                 parent=self)
            return

        try:
            with Session() as session, session.begin():
                user = session.get(User, user_id)
                if user is None:
                    messagebox.showerror("Ошибка", "Пользователь не найден",
                                         parent=self)
                    return
                user.is_active = not user.is_active
                login = user.login
                new_state = "разблокирован" if user.is_active else "заблокирован"
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось изменить статус.",
                                 parent=self)
            return

        messagebox.showinfo("Готово", f"Пользователь {login} {new_state}",
                            parent=self)
        self._refresh()


# Диалог добавления пользователя
class AddUserDialog(tk.Toplevel):
    def __init__(self, master, on_success):
        super().__init__(master)
        self.transient(master)
        self.grab_set()
        self.title("Добавление пользователя")
        self.geometry("420x340")
        self.resizable(False, False)
        self.on_success = on_success

        # Свободные ветеринары (без user_id)
        self._free_vets: list[tuple[int, str]] = []
        try:
            with Session() as session:
                rows = (session.query(Vet)
                        .filter(Vet.user_id.is_(None))
                        .order_by(Vet.full_name).all())
                self._free_vets = [(v.id, v.full_name) for v in rows]
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось загрузить ветеринаров:\n{e}",
                                 parent=self)

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        self.login_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.role_var = tk.StringVar()
        self.vet_var = tk.StringVar(value="—")

        ttk.Label(frm, text="Логин:").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.login_var).grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Пароль:").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.password_var, show="*").grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Повторите:").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.confirm_var, show="*").grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Роль:").grid(row=3, column=0, sticky="w", pady=4)
        values = _role_to_labels()
        self.role_combo = ttk.Combobox(frm, textvariable=self.role_var,
                                       values=values, state="readonly")
        self.role_combo.grid(row=3, column=1, sticky="ew", pady=4)
        self.role_var.set(values[0])
        self.role_combo.bind("<<ComboboxSelected>>", self._on_role_change)

        self.vet_label = ttk.Label(frm, text="Ветеринар:")
        self.vet_combo = ttk.Combobox(
            frm, textvariable=self.vet_var, state="readonly",
            values=["—"] + [name for _, name in self._free_vets],
        )
        self.vet_label.grid(row=4, column=0, sticky="w", pady=4)
        self.vet_combo.grid(row=4, column=1, sticky="ew", pady=4)

        btns = ttk.Frame(frm)
        btns.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Создать", command=self._on_save).pack(side="right")

        self._update_vet_visibility()

    def _on_role_change(self, event=None):
        self._update_vet_visibility()

    def _update_vet_visibility(self):
        is_vet = _label_to_role_name(self.role_var.get()) == RoleName.VET.value
        if is_vet:
            self.vet_label.grid()
            self.vet_combo.grid()
        else:
            self.vet_label.grid_remove()
            self.vet_combo.grid_remove()

    def _on_save(self) -> None:
        login = self.login_var.get().strip()
        password = self.password_var.get()
        confirm = self.confirm_var.get()
        role_name = _label_to_role_name(self.role_var.get())

        if not login or not password:
            messagebox.showwarning("Внимание", "Заполните логин и пароль", parent=self)
            return
        if len(password) < 8:
            messagebox.showwarning("Внимание", "Пароль не короче 8 символов", parent=self)
            return
        if password != confirm:
            messagebox.showwarning("Внимание", "Пароль и подтверждение не совпадают", parent=self)
            return
        if role_name is None:
            messagebox.showwarning("Внимание", "Выберите роль", parent=self)
            return

        vet_id = None
        if role_name == RoleName.VET.value:
            selected = self.vet_var.get()
            if not selected or selected == "—":
                messagebox.showwarning("Внимание",
                                       "Выберите ветеринара для этой учётной записи",
                                       parent=self)
                return
            vet_id = next((vid for vid, name in self._free_vets if name == selected), None)
            if vet_id is None:
                messagebox.showerror("Ошибка", "Ветеринар не найден", parent=self)
                return

        try:
            with Session() as session, session.begin():
                if session.query(User).filter(User.login == login).first():
                    messagebox.showerror("Ошибка",
                                         f"Пользователь «{login}» уже существует",
                                         parent=self)
                    return
                role = session.query(Role).filter(Role.name == role_name).first()
                if role is None:
                    messagebox.showerror("Ошибка", f"Роль «{role_name}» не найдена", parent=self)
                    return
                user = User(login=login, password_hash=hash_password(password),
                            is_active=True, role=role)
                session.add(user)
                session.flush()   # получить user.id

                if vet_id is not None:
                    vet = session.get(Vet, vet_id)
                    if vet is not None:
                        vet.user_id = user.id
        except Exception as e:
            messagebox.showerror("Ошибка БД",
                                 f"Не удалось создать пользователя",
                                 parent=self)
            return

        messagebox.showinfo("Готово", f"Пользователь «{login}» создан", parent=self)
        self.on_success()
        master = self.master
        self.destroy()
        master.lift()
        master.focus_force()