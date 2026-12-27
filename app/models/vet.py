from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

from typing import Optional


class Vet(Base):
    __tablename__ = "vet"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="работает", server_default="работает"
    )

    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )

    user: Mapped[Optional["User"]] = relationship("User", back_populates="vet")

    specializations: Mapped[list["Specialization"]] = relationship(
        "Specialization", secondary="vet_specialization", back_populates="vets"
    )
    appointments: Mapped[list["Appointment"]] = relationship("Appointment", back_populates="vet", passive_deletes=True)
    visits: Mapped[list["Visit"]] = relationship("Visit", back_populates="vet", passive_deletes=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('работает', 'уволен', 'отпуск', 'больничный')",
            name="ck_vet_status",
        ),
        CheckConstraint(
            "phone ~ '^\\+7[0-9]{10}$'",
            name="ck_vet_phone_format",
        ),
    )


class Specialization(Base):
    __tablename__ = "specialization"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    vets: Mapped[list["Vet"]] = relationship(
        "Vet", secondary="vet_specialization", back_populates="specializations"
    )


class VetSpecialization(Base):
    __tablename__ = "vet_specialization"

    vet_id: Mapped[int] = mapped_column(
        ForeignKey("vet.id", ondelete="CASCADE"), primary_key=True
    )
    specialization_id: Mapped[int] = mapped_column(
        ForeignKey("specialization.id", ondelete="CASCADE"), primary_key=True, index=True
    )