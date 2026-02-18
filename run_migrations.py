#!/usr/bin/env python3
"""
Manual migration runner script.
This script can be run independently to apply database migrations.
"""

import sys
import os
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

from app.core.migrations import (
    run_database_migrations, 
    check_migration_status, 
    create_migration,
    get_migration_history
)

def main():
    """Main function to run migrations."""
    print("🔄 Database Migration Runner")
    print("=" * 50)
    
    # Check current status
    print("\n📊 Checking current migration status...")
    current_status = check_migration_status()
    
    # Show migration history
    print("\n📋 Migration History:")
    get_migration_history()
    
    # Run migrations
    print("\n🚀 Running database migrations...")
    success = run_database_migrations()
    
    if success:
        print("\n✅ Migrations completed successfully!")
        print("\n📊 Final migration status:")
        check_migration_status()
    else:
        print("\n❌ Migrations failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
