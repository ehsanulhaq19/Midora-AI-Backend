"""add pending and failure to subscription status

Revision ID: 4cf0035f38ab
Revises: 3cf0035f38ab
Create Date: 2025-11-27 21:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4cf0035f38ab'
down_revision: Union[str, None] = '3cf0035f38ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Add PENDING and FAILURE to subscriptionstatus enum.
    PostgreSQL requires adding enum values using ALTER TYPE.
    Existing database enum uses uppercase (ACTIVE, CANCELED, etc.), so we add uppercase to match.
    Note: Even though Python enum uses lowercase values, SQLAlchemy may convert or the database expects uppercase.
    """
    # Add uppercase values to match existing database enum pattern
    # PostgreSQL doesn't support IF NOT EXISTS in ALTER TYPE ADD VALUE
    # We'll use a DO block to handle the case where values might already exist
    op.execute("""
        DO $$ 
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_enum 
                WHERE enumlabel = 'PENDING' 
                AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'subscriptionstatus')
            ) THEN
                ALTER TYPE subscriptionstatus ADD VALUE 'PENDING';
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$ 
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_enum 
                WHERE enumlabel = 'FAILURE' 
                AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'subscriptionstatus')
            ) THEN
                ALTER TYPE subscriptionstatus ADD VALUE 'FAILURE';
            END IF;
        END $$;
    """)


def downgrade() -> None:
    """
    Remove PENDING and FAILURE from subscriptionstatus enum.
    Note: PostgreSQL does not support removing enum values directly.
    This would require recreating the enum type and updating all references.
    """
    # PostgreSQL doesn't support removing enum values directly
    # This is a complex operation that would require:
    # 1. Create new enum without pending/failure
    # 2. Update all columns to use new enum
    # 3. Drop old enum
    # For now, we'll leave a comment indicating this limitation
    pass

