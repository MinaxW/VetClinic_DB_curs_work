from dataclasses import dataclass
from typing import Optional


@dataclass
class CurrentUser:
    user_id: Optional[int] = None
    login: Optional[str] = None
    role_name: Optional[str] = None   # "admin" | "registrar" | "vet"

    @property
    def is_authenticated(self) -> bool:
        return self.user_id is not None

    def set(self, user_id: int, login: str, role_name: str) -> None:
        self.user_id = user_id
        self.login = login
        self.role_name = role_name

    def clear(self) -> None:
        self.user_id = None
        self.login = None
        self.role_name = None


current_user = CurrentUser()   # синглтон на процесс