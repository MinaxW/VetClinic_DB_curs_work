import tkinter as tk
from tkinter import messagebox, ttk

from app.core.user_session_state import current_user
from app.models.enums import RoleName
from app.services.permissions import ADMIN_ONLY, ADMIN_AND_REGISTRAR, ALL_ROLES, has_role, require_role


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Ветклиника — {current_user.login}")
        self.geometry("900x600")

        self.logout_requested = False  # True — выход из учётной записи; False — выход из программы

        self._build_menu()
        self._build_content()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        profile_menu = tk.Menu(menubar, tearoff=0)
        profile_menu.add_command(label="Сменить пароль", command=self._on_change_password)
        profile_menu.add_separator()
        profile_menu.add_command(label="Выйти", command=self._on_logout)
        menubar.add_cascade(label="Учётная запись", menu=profile_menu)

        # Сущности, доступные админу и регистратору
        if has_role(*ADMIN_AND_REGISTRAR):
            ops_menu = tk.Menu(menubar, tearoff=0)
            ops_menu.add_command(label="Хозяева", command=self._on_owners)
            ops_menu.add_command(label="Питомцы", command=self._on_pets)
            ops_menu.add_command(label="Записи на приём", command=self._on_appointments)
            ops_menu.add_command(label="Приёмы", command=self._on_visits)
            menubar.add_cascade(label="Работа", menu=ops_menu)

            import_menu = tk.Menu(menubar, tearoff=0)

            import_menu.add_command(label="Импорт данных", command=self._on_import)
            menubar.add_cascade(label="Импорт данных", menu=import_menu)

        # Записи и приёмы для ветеринара
        elif has_role(RoleName.VET.value):
            ops_menu = tk.Menu(menubar, tearoff=0)
            ops_menu.add_command(label="Мои записи", command=self._on_appointments)
            ops_menu.add_command(label="Мои приёмы", command=self._on_visits)
            menubar.add_cascade(label="Работа", menu=ops_menu)

        # Отчёты
        if has_role(*ADMIN_AND_REGISTRAR):
            rep_menu = tk.Menu(menubar, tearoff=0)
            rep_menu.add_command(label="Отчёты", command=self._on_reports)
            menubar.add_cascade(label="Отчёты", menu=rep_menu)

        # Администрирование
        if has_role(*ADMIN_ONLY):
            adm_menu = tk.Menu(menubar, tearoff=0)
            adm_menu.add_command(label="Пользователи", command=self._on_users)
            adm_menu.add_command(label="Резервная копия", command=self._on_backup)
            menubar.add_cascade(label="Администрирование", menu=adm_menu)

            refs_menu = tk.Menu(menubar, tearoff=0)
            refs_menu.add_command(label="Виды животных", command=self._on_species)
            refs_menu.add_command(label="Породы", command=self._on_breeds)
            refs_menu.add_command(label="Диагнозы", command=self._on_diagnosis)
            refs_menu.add_separator()
            refs_menu.add_command(label="Ветеринары", command=self._on_vets)
            refs_menu.add_command(label="Специализации", command=self._on_specializations)
            refs_menu.add_command(label="Лекарства", command=self._on_medicines)
            refs_menu.add_command(label="Услуги", command=self._on_services)
            menubar.add_cascade(label="Справочники", menu=refs_menu)

        self.config(menu=menubar)

    def _build_content(self) -> None:
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="Выберите действие в меню.").pack()

    def _on_change_password(self) -> None:
        from app.ui_forms.change_password import ChangePasswordDialog
        ChangePasswordDialog(self)

    @require_role(*ADMIN_ONLY)
    def _on_users(self) -> None:
        from app.ui_forms.admin.users import UsersWindow
        UsersWindow(self)

    # При нажатии "Выйти из учётной записи"
    def _on_logout(self) -> None:
        if messagebox.askokcancel("Выход", "Выйти из учётной записи?", parent=self):
            self.logout_requested = True
            self.destroy()

    # Кнопка X = выход из программы
    def _on_close(self) -> None:
        if messagebox.askokcancel("Выход", "Завершить работу программы?", parent=self):
            self.logout_requested = False
            self.destroy()

    @require_role(*ADMIN_AND_REGISTRAR)
    def _on_owners(self) -> None:
        from app.ui_forms.owner.list import show_owners
        show_owners(self)

    @require_role(*ADMIN_ONLY)
    def _on_specializations(self) -> None:
        from app.ui_forms.ref_books.specialization import show_specializations
        show_specializations(self)

    @require_role(*ADMIN_ONLY)
    def _on_species(self) -> None:
        from app.ui_forms.ref_books.species import show_species
        show_species(self)

    @require_role(*ADMIN_ONLY)
    def _on_breeds(self) -> None:
        from app.ui_forms.ref_books.breed import show_breeds
        show_breeds(self)

    @require_role(*ADMIN_ONLY)
    def _on_diagnosis(self) -> None:
        from app.ui_forms.ref_books.diagnosis import show_diagnosis
        show_diagnosis(self)

    @require_role(*ADMIN_ONLY)
    def _on_vets(self) -> None:
        from app.ui_forms.ref_books.vet import show_vets
        show_vets(self)

    @require_role(*ADMIN_ONLY)
    def _on_medicines(self) -> None:
        from app.ui_forms.ref_books.medicine import show_medicines
        show_medicines(self)

    @require_role(*ADMIN_ONLY)
    def _on_services(self) -> None:
        from app.ui_forms.ref_books.service import show_services
        show_services(self)

    @require_role(*ADMIN_AND_REGISTRAR)
    def _on_pets(self) -> None:
        from app.ui_forms.pet.list import show_pets
        show_pets(self)

    @require_role(*ALL_ROLES)
    def _on_appointments(self) -> None:
        from app.ui_forms.appointment.list import show_appointments
        show_appointments(self)

    @require_role(*ALL_ROLES)
    def _on_visits(self) -> None:
        from app.ui_forms.visit.list import show_visits
        show_visits(self)

    @require_role(*ADMIN_AND_REGISTRAR)
    def _on_reports(self) -> None:
        from app.ui_forms.reports.report_window import ReportsWindow
        ReportsWindow(self)

    @require_role(*ADMIN_ONLY)
    def _on_backup(self) -> None:
        from app.ui_forms.admin.backup import BackupWindow
        BackupWindow(self)

    @require_role(*ADMIN_AND_REGISTRAR)
    def _on_import(self) -> None:
        from app.ui_forms.import_window import ImportWindow
        ImportWindow(self)