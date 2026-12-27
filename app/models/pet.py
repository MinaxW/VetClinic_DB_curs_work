from typing import Optional

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Pet(Base):
    __tablename__ = "pet"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("owner.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species_id: Mapped[int] = mapped_column(
        ForeignKey("species.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    breed_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("breed.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    gender: Mapped[str] = mapped_column(String(10), nullable=False)
    age: Mapped[Optional[str]] = mapped_column(Integer, nullable=True)

    owner: Mapped["Owner"] = relationship("Owner", back_populates="pets")
    species: Mapped["Species"] = relationship("Species")
    breed: Mapped[Optional["Breed"]] = relationship("Breed")
    appointments: Mapped[list["Appointment"]] = relationship("Appointment", back_populates="pet", passive_deletes=TrueZ)
    visits: Mapped[list["Visit"]] = relationship("Visit", back_populates="pet", passive_deletes=True)

    __table_args__ = (
        CheckConstraint("gender IN ('М', 'Ж')", name="ck_pet_gender"),
        CheckConstraint("age IS NULL OR age >= 0", name="ck_pet_age_non_negative"),
    )


class Species(Base):
    __tablename__ = "species"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    breeds: Mapped[list["Breed"]] = relationship("Breed", back_populates="species", passive_deletes=True)


class Breed(Base):
    __tablename__ = "breed"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species_id: Mapped[int] = mapped_column(
        ForeignKey("species.id", ondelete="RESTRICT"), nullable=False
    )
    species: Mapped["Species"] = relationship("Species", back_populates="breeds")

    __table_args__ = (
        UniqueConstraint("species_id", "name", name="uq_breed_species_name"),
    )