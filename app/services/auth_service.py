from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.models.auth import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def authenticate(session: Session, login: str, password: str) -> tuple[Optional[User], Optional[str]]:
    user = session.query(User).filter(User.login == login).first()
    if user is None or not verify_password(password, user.password_hash):
        return None, "Неверный логин или пароль"
    if not user.is_active:
        return None, "Учётная запись заблокирована. Обратитесь к администратору."
    return user, None