from dataclasses import dataclass
from typing import Optional


@dataclass
class CurrentUser:
    user_id: Optional[int] = None
    login: Optional[str] = None
    role_name: Optional[str] = None   # "admin" | "registrar" | "vet"
    vet_id: Optional[int] = None

    @property
    def is_authenticated(self) -> bool:
        return self.user_id is not None

    def set(self, user_id: int, login: str, role_name: str,
            vet_id: Optional[int] = None) -> None:
        self.user_id = user_id
        self.login = login
        self.role_name = role_name
        self.vet_id = vet_id

    def clear(self) -> None:
        self.user_id = None
        self.login = None
        self.role_name = None
        self.vet_id = None


current_user = CurrentUser()   # синглтон на процесс