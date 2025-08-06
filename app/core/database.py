# app/core/database.py
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Individual database configuration variables
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

# Database configuration with fallback
if all([DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME]):
    # Use individual environment variables if all are provided
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
else:
    # Fallback to DATABASE_URL or default
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://username:password@localhost:3306/askwise_db"
    )

# Create engine with connection pooling
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Validates connections before use
    echo=False  # Set to True for SQL debugging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Function to create all tables
def create_tables():
    """Create all database tables"""
    try:
        # Import all models to register them with Base
        from app.models.user import User
        from app.models.chat_session import ChatSession, ChatMessage

        # Create all tables using the shared Base
        Base.metadata.create_all(bind=engine)
        print("✅ All database tables created/verified successfully!")

    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        # Fallback to manual creation for chat tables
        print("🔄 Trying manual table creation for chat tables...")
        create_chat_tables_manual()
        raise

# Function to test database connection
def test_connection():
    """Test database connection"""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            print("✅ Database connection successful!")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False