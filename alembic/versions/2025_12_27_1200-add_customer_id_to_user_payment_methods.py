"""Add customer_id to user_payment_methods

Revision ID: add_customer_id_user_payment_methods
Revises: 946c47cbf7e2
Create Date: 2025-12-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_customer_id_user_payment_methods'
down_revision: Union[str, Sequence[str], None] = '946c47cbf7e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('user_payment_methods', sa.Column('customer_id', sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('user_payment_methods', 'customer_id')

