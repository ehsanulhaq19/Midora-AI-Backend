"""add lowercase billing cycle values for backward compatibility

Revision ID: 4cf0035f38ad
Revises: 4cf0035f38ab
Create Date: 2025-11-27 21:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4cf0035f38ad'
down_revision: Union[str, None] = '4cf0035f38ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Add lowercase 'monthly' and 'annual' to billingcycle enum for backward compatibility.
    Note: Code now normalizes to uppercase, but this ensures any legacy lowercase values work.
    """
    # Add lowercase values for backward compatibility
    # PostgreSQL doesn't support IF NOT EXISTS in ALTER TYPE ADD VALUE
    # We'll use a DO block to handle the case where values might already exist
    op.execute("""
        DO $$ 
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_enum 
                WHERE enumlabel = 'monthly' 
                AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'billingcycle')
            ) THEN
                ALTER TYPE billingcycle ADD VALUE 'monthly';
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$ 
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_enum 
                WHERE enumlabel = 'annual' 
                AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'billingcycle')
            ) THEN
                ALTER TYPE billingcycle ADD VALUE 'annual';
            END IF;
        END $$;
    """)


def downgrade() -> None:
    """
    Remove lowercase values from billingcycle enum.
    Note: PostgreSQL does not support removing enum values directly.
    This would require recreating the enum type and updating all references.
    """
    # PostgreSQL doesn't support removing enum values directly
    # This is a complex operation that would require:
    # 1. Create new enum without lowercase values
    # 2. Update all columns to use new enum
    # 3. Drop old enum
    # For now, we'll leave a comment indicating this limitation
    pass

