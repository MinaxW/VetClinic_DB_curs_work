from typing import Optional

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Pet(Base):
    __tablename__ = "pet"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("owner.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species: Mapped[str] = mapped_column(String(100), nullable=False)
    breed: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)
    age: Mapped[Optional[str]] = mapped_column(Integer, nullable=True)

    owner: Mapped["Owner"] = relationship("Owner", back_populates="pets")
    appointments: Mapped[list["Appointment"]] = relationship("Appointment", back_populates="pet")
    visits: Mapped[list["Visit"]] = relationship("Visit", back_populates="pet")

    __table_args__ = (
        CheckConstraint("gender IN ('М', 'Ж')", name="ck_pet_gender"),
        CheckConstraint("age IS NULL OR age >= 0", name="ck_pet_age_non_negative"),
    )