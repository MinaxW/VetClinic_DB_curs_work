"""data migration species, breed, diagnosis

Revision ID: 28c5b0ce4fea
Revises: 1c138fddab23
Create Date: 2026-12-27 13:09:37.589030

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '28c5b0ce4fea'
down_revision: Union[str, Sequence[str], None] = '1c138fddab23'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Создать справочники
    op.create_table(
        "species",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "breed",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("species_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["species_id"], ["species.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("species_id", "name", name="uq_breed_species_name"),
    )
    op.create_table(
        "diagnosis",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    # 2. Заполнить species из pet.species
    op.execute("INSERT INTO species (name) SELECT DISTINCT species FROM pet")

    # 3. Заполнить breed из pet
    op.execute("""
        INSERT INTO breed (name, species_id)
        SELECT DISTINCT pet.breed, species.id
        FROM pet
        JOIN species ON species.name = pet.species
        WHERE pet.breed IS NOT NULL
    """)

    # 4. Заполнить diagnosis из visit.diagnosis
    op.execute("""
        INSERT INTO diagnosis (name)
        SELECT DISTINCT diagnosis FROM visit
        WHERE diagnosis IS NOT NULL
    """)

    # 5. Добавить FK-колонки
    op.add_column("pet", sa.Column("species_id", sa.Integer(), nullable=True))
    op.add_column("pet", sa.Column("breed_id", sa.Integer(), nullable=True))
    op.add_column("visit", sa.Column("diagnosis_id", sa.Integer(), nullable=True))

    # 6. Заполнить FK из текста
    op.execute("""
        UPDATE pet SET species_id = (
            SELECT id FROM species WHERE name = pet.species
        )
    """)
    op.execute("""
        UPDATE pet SET breed_id = (
            SELECT breed.id FROM breed
            JOIN species ON species.id = breed.species_id
            WHERE breed.name = pet.breed AND species.name = pet.species
        )
        WHERE pet.breed IS NOT NULL
    """)
    op.execute("""
        UPDATE visit SET diagnosis_id = (
            SELECT id FROM diagnosis WHERE name = visit.diagnosis
        )
        WHERE visit.diagnosis IS NOT NULL
    """)

    # 7. species_id — NOT NULL
    op.alter_column("pet", "species_id", nullable=False)

    # 8. FK-ограничения
    op.create_foreign_key("fk_pet_species", "pet", "species",
                          ["species_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_pet_breed", "pet", "breed",
                          ["breed_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_visit_diagnosis", "visit", "diagnosis",
                          ["diagnosis_id"], ["id"], ondelete="RESTRICT")

    # 9. Индексы
    op.create_index("ix_pet_species_id", "pet", ["species_id"])
    op.create_index("ix_pet_breed_id", "pet", ["breed_id"])
    op.create_index("ix_visit_diagnosis_id", "visit", ["diagnosis_id"])

    # 10. Удалить текстовые колонки
    op.drop_column("pet", "species")
    op.drop_column("pet", "breed")
    op.drop_column("visit", "diagnosis")


def downgrade() -> None:
    # 1. Вернуть текстовые колонки
    op.add_column("pet", sa.Column("species", sa.String(100), nullable=True))
    op.add_column("pet", sa.Column("breed", sa.String(100), nullable=True))
    op.add_column("visit", sa.Column("diagnosis", sa.String(500), nullable=True))

    # 2. Восстановить данные
    op.execute("""
        UPDATE pet SET species = (
            SELECT name FROM species WHERE id = pet.species_id
        )
    """)
    op.execute("""
        UPDATE pet SET breed = (
            SELECT name FROM breed WHERE id = pet.breed_id
        )
        WHERE pet.breed_id IS NOT NULL
    """)
    op.execute("""
        UPDATE visit SET diagnosis = (
            SELECT name FROM diagnosis WHERE id = visit.diagnosis_id
        )
        WHERE visit.diagnosis_id IS NOT NULL
    """)

    # 3. species — NOT NULL
    op.alter_column("pet", "species", nullable=False)

    # 4. Удалить индексы
    op.drop_index("ix_visit_diagnosis_id")
    op.drop_index("ix_pet_breed_id")
    op.drop_index("ix_pet_species_id")

    # 5. Удалить FK
    op.drop_constraint("fk_visit_diagnosis", "visit", type_="foreignkey")
    op.drop_constraint("fk_pet_breed", "pet", type_="foreignkey")
    op.drop_constraint("fk_pet_species", "pet", type_="foreignkey")

    # 6. Удалить FK-колонки
    op.drop_column("visit", "diagnosis_id")
    op.drop_column("pet", "breed_id")
    op.drop_column("pet", "species_id")

    # 7. Удалить справочники
    op.drop_table("diagnosis")
    op.drop_table("breed")
    op.drop_table("species")