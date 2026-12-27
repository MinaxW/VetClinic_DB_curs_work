from sqlalchemy import String, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from typing import Optional

from app.core.db import Base


class Owner(Base):
    __tablename__ = "owner"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    pets: Mapped[list["Pet"]] = relationship("Pet", back_populates="owner", passive_deletes=True)

    __table_args__ = (
        CheckConstraint(
            "phone ~ '^\\+7[0-9]{10}$'",
            name="ck_owner_phone_format",
        ),
    )