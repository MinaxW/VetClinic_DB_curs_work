"""fix receipt item constraint

Revision ID: aca6da806e96
Revises: db42b11552fa
Create Date: 2026-12-27 16:22:45.358153

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aca6da806e96'
down_revision: Union[str, Sequence[str], None] = 'db42b11552fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_receipt_item_has_target", "receipt_item", type_="check")
    op.create_check_constraint(
        "ck_receipt_item_xor_target",
        "receipt_item",
        "(service_id IS NOT NULL) <> (medicine_id IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_receipt_item_xor_target", "receipt_item", type_="check")
    op.create_check_constraint(
        "ck_receipt_item_has_target",
        "receipt_item",
        "service_id IS NOT NULL OR medicine_id IS NOT NULL",
    )
