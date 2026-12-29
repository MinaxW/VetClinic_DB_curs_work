
"""add tsvector for medicine

Revision ID: c24bfeb77541
Revises: fcf6803684a7
Create Date: 2026-12-29 14:00:07.823489
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c24bfeb77541"
down_revision: Union[str, Sequence[str], None] = "fcf6803684a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Временно разрешаем NULL, чтобы добавить колонку
    # в таблицу, где уже могут быть записи
    op.add_column("medicine",
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True,)
    )

    # Функция формирования поискового вектора
    op.execute("""
        CREATE FUNCTION medicine_search_vector_update()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            NEW.search_vector :=
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.name, '')
                    ),
                    'A'
                )
                ||
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.form, '')
                    ),
                    'B'
                )
                ||
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.manufacturer, '')
                    ),
                    'C'
                );

            RETURN NEW;
        END;
        $$;
    """)

    # Триггер для новых записей
    op.execute("""
        CREATE TRIGGER trg_medicine_search_vector_insert
        BEFORE INSERT ON medicine
        FOR EACH ROW
        EXECUTE FUNCTION medicine_search_vector_update();
    """)

    # Триггер для изменения текстовых полей
    op.execute("""
        CREATE TRIGGER trg_medicine_search_vector_update
        BEFORE UPDATE OF name, form, manufacturer ON medicine
        FOR EACH ROW
        EXECUTE FUNCTION medicine_search_vector_update();
    """)

    # Заполняем поисковые векторы существующих записей
    op.execute("""
        UPDATE medicine
        SET search_vector =
            setweight(
                to_tsvector(
                    'pg_catalog.russian',
                    coalesce(name, '')
                ),
                'A'
            )
            ||
            setweight(
                to_tsvector(
                    'pg_catalog.russian',
                    coalesce(form, '')
                ),
                'B'
            )
            ||
            setweight(
                to_tsvector(
                    'pg_catalog.russian',
                    coalesce(manufacturer, '')
                ),
                'C'
            );
    """)

    # Теперь можно запретить NULL
    op.alter_column(
        "medicine",
        "search_vector",
        existing_type=postgresql.TSVECTOR(),
        nullable=False,
    )

    # GIN-индекс для полнотекстового поиска
    op.create_index(
        "ix_medicine_search_vector",
        "medicine",
        ["search_vector"],
        unique=False,
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_medicine_search_vector",
        table_name="medicine",
    )

    op.execute("""
        DROP TRIGGER IF EXISTS trg_medicine_search_vector_update
        ON medicine;
    """)

    op.execute("""
        DROP TRIGGER IF EXISTS trg_medicine_search_vector_insert
        ON medicine;
    """)

    op.execute("""
        DROP FUNCTION IF EXISTS medicine_search_vector_update();
    """)

    op.drop_column("medicine", "search_vector")