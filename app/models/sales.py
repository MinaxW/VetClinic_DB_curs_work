from typing import Optional

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from decimal import Decimal

from app.core.db import Base

class Receipt(Base):
    __tablename__ = "receipt"
    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(
        ForeignKey("visit.id", ondelete="RESTRICT"), nullable=False, unique=True
    )

    visit: Mapped["Visit"] = relationship("Visit", back_populates="receipt")
    items: Mapped[list["ReceiptItem"]] = relationship(
        "ReceiptItem", back_populates="receipt", cascade="all, delete-orphan"
    )


class ReceiptItem(Base):
    __tablename__ = "receipt_item"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(
        ForeignKey("receipt.id", ondelete="CASCADE"), nullable=False, index=True
    )
    service_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("service.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    medicine_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("medicine.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    receipt: Mapped[Receipt] = relationship("Receipt", back_populates="items")
    service: Mapped[Optional["Service"]] = relationship("Service")
    medicine: Mapped[Optional["Medicine"]] = relationship("Medicine")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_receipt_item_quantity"),
        CheckConstraint("price >= 0", name="ck_receipt_item_price"),
        CheckConstraint(
            "(service_id IS NOT NULL) <> (medicine_id IS NOT NULL)",
            name="ck_receipt_item_has_target",
        ),
    )