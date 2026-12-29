from sqlalchemy import CheckConstraint, String, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from decimal import Decimal
from sqlalchemy.dialects.postgresql import TSVECTOR

from app.core.db import Base
from app.models.enums import MedicineStatus


class Medicine(Base):
    __tablename__ = "medicine"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    form: Mapped[str] = mapped_column(String(100), nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(200), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=MedicineStatus.IN_STOCK.value,
        server_default=MedicineStatus.IN_STOCK.value,
    )
    search_vector: Mapped[str] = mapped_column(
        TSVECTOR,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_medicine_price"),
        CheckConstraint("status IN ('в наличии', 'нет в наличии', 'снято')",
                        name="ck_medicine_status"),
        UniqueConstraint("name", "form", "manufacturer",
                         name="uq_medicine_name_form_manufacturer"),
    )