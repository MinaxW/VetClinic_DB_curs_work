from sqlalchemy import CheckConstraint, Integer, String, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from decimal import Decimal

from app.core.db import Base
from app.models.enums import ServiceStatus


class Service(Base):
    __tablename__ = "service"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=ServiceStatus.ACTIVE.value,
        server_default=ServiceStatus.ACTIVE.value,
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_service_price"),
        CheckConstraint("status IN ('доступна', 'не предоставляется')", name="ck_service_status"),
        UniqueConstraint("name", name="uq_service_name"),
    )