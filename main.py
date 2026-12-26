import app.models
from app.core.user_session_state import current_user
from app.ui_forms.login import show_login
from app.ui_forms.main_window import MainWindow


def run() -> None:
    # Первый вход при запуске
    if not show_login():
        return

    while True:
        window = MainWindow()
        window.mainloop()
        current_user.clear()

        if not window.logout_requested:
            return  # пользователь вышел из программы

        # Пользователь нажал "Выйти из учётной записи" — показываем вход снова
        if not show_login():
            return


if __name__ == "__main__":
    run()