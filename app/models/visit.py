from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

class Visit(Base):
    __tablename__ = "visit"

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("appointment.id", ondelete="RESTRICT"), nullable=True, unique=True
    )
    pet_id: Mapped[int] = mapped_column(
        ForeignKey("pet.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    vet_id: Mapped[int] = mapped_column(
        ForeignKey("vet.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    visit_datetime: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, index=True
    )
    complaints:Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosis_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("diagnosis.id", ondelete="RESTRICT"), nullable=True, index=True
    )

    appointment: Mapped[Optional["Appointment"]] = relationship("Appointment", back_populates="visit")
    pet: Mapped["Pet"] = relationship("Pet", back_populates="visits")
    vet: Mapped["Vet"] = relationship("Vet", back_populates="visits")
    diagnosis: Mapped[Optional["Diagnosis"]] = relationship("Diagnosis")

    conclusion: Mapped[Optional["VetConclusion"]] = relationship(
        "VetConclusion", back_populates="visit", uselist=False, passive_deletes=True
    )
    receipt: Mapped["Receipt"] = relationship(
        "Receipt", back_populates="visit", uselist=False, passive_deletes=True
    )


class Diagnosis(Base):
    __tablename__ = "diagnosis"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)