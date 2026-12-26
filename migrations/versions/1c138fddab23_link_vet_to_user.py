"""link vet to user

Revision ID: 1c138fddab23
Revises: a007675b2ec4
Create Date: 2026-12-26 23:19:58.738877

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1c138fddab23'
down_revision: Union[str, Sequence[str], None] = 'a007675b2ec4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('vet', sa.Column('user_id', sa.Integer(), nullable=True))
    op.create_unique_constraint('uq_vet_user_id', 'vet', ['user_id'])
    op.create_foreign_key(
        'fk_vet_user_id_users', 'vet', 'users',
        ['user_id'], ['id'], ondelete='SET NULL',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_vet_user_id_users', 'vet', type_='foreignkey')
    op.drop_constraint('uq_vet_user_id', 'vet', type_='unique')
    op.drop_column('vet', 'user_id')