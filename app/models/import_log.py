from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ImportLog(Base):
    __tablename__ = "import_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now())
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    total_rows: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0")
    imported_rows: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0")
    rejected_rows: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0")
    error_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    protocol_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'success', 'partial', 'failed')",
            name="ck_import_log_status",
        ),
    )