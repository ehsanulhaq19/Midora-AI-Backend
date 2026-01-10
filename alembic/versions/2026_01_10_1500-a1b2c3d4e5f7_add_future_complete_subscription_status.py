"""Add FUTURE_COMPLETE subscription status

Revision ID: a1b2c3d4e5f7
Revises: 06cf03223252
Create Date: 2026-01-10 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f7'
down_revision: Union[str, Sequence[str], None] = '06cf03223252'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Upgrade schema.
    
    Adds FUTURE_COMPLETE status to subscription status enum.
    This status is used when a user cancels their subscription but wants to complete
    the current billing period before cancellation becomes effective.
    """
    
    connection = op.get_bind()
    
    # For PostgreSQL
    if connection.dialect.name == 'postgresql':
        connection.execute(
            sa.text("ALTER TYPE subscriptionstatus ADD VALUE 'FUTURE_COMPLETE'")
        )
    
    # For other databases, you might need different approaches
    # SQLite doesn't support ALTER TYPE for enums
    # MySQL uses ENUM directly in column definition


def downgrade() -> None:
    """
    Downgrade schema.
    
    Note: PostgreSQL does not support removing enum values that are already in use.
    This would be a breaking change if any subscriptions have FUTURE_COMPLETE status.
    """
    
    # PostgreSQL doesn't support removing enum values directly
    # If you need to downgrade, you would need to:
    # 1. Update all FUTURE_COMPLETE subscriptions to a different status
    # 2. Create a new type without FUTURE_COMPLETE
    # 3. Alter the column to use the new type
    # 4. Drop the old type
    
    # For now, we leave this as a no-op since downgrade is not recommended
    pass

