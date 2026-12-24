from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Appointment(Base):
    __tablename__ = "appointment"

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column(
        ForeignKey("pet.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    vet_id: Mapped[int] = mapped_column(
        ForeignKey("vet.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="запланирована", server_default="запланирована"
    )

    pet: Mapped["Pet"] = relationship("Pet", back_populates="appointments")
    vet: Mapped["Vet"] = relationship("Vet", back_populates="appointments")
    visit: Mapped[Optional["Visit"]] = relationship("Visit", back_populates="appointment")

    __table_args__ = (
        CheckConstraint(
            "status IN ('запланирована', 'отменена', 'завершена', 'неявка')",
            name="ck_appointment_status",
        ),
    )