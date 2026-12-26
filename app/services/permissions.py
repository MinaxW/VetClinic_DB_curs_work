from functools import wraps
from tkinter import messagebox

from app.core.user_session_state import current_user
from app.models.enums import RoleName

# Проверка для условий в коде (показ/скрытие кнопок)
def has_role(*roles: str) -> bool:
    return current_user.role_name in roles


# Декоратор для обработчиков кнопок
def require_role(*roles: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_user.role_name not in roles:
                messagebox.showerror(
                    "Доступ запрещён",
                    "Недостаточно прав для выполнения операции.",
                )
                return None
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# Наборы ролей для частых случаев
ALL_ROLES = (RoleName.ADMIN.value, RoleName.REGISTRAR.value, RoleName.VET.value)
ADMIN_ONLY = (RoleName.ADMIN.value,)
ADMIN_AND_REGISTRAR = (RoleName.ADMIN.value, RoleName.REGISTRAR.value)