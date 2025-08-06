#
# This file should be located at: app/services/auth.py
#
import os
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

# Load environment variables
load_dotenv()

# --- Configuration ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

SECRET_KEY = os.getenv("JWT_SECRET", "a-very-secret-key-that-you-should-change")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", 60))

# Import database components
from app.core.database import get_db
from app.models.user import User


# --- User Management Functions ---
def get_user_by_email(email: str, db: Session) -> Optional[dict]:
    """Retrieves a user from the database by email."""
    print(f"🔍 get_user_by_email called with email: '{email}'")

    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            print(f"✅ Found user in database: {user.email}")
            return {
                "id": str(user.id),
                "email": user.email,
                "name": user.name,
                "hashed_password": user.hashed_password,
                "created_at": user.created_at.isoformat()
            }
        else:
            print(f"❌ User not found in database for email: {email}")
            return None
    except Exception as e:
        print(f"❌ Database error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


# --- Password Hashing Functions ---
def hash_password(password: str) -> str:
    """Hashes a plain text password."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against a hashed one."""
    return pwd_context.verify(plain_password, hashed_password)


# --- JWT Token Functions ---
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a new JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> dict:
    """Verifies a JWT token and returns its payload."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print(f"🔍 Token verification successful: {payload}")
        return payload
    except JWTError as e:
        print(f"❌ Token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate token credentials."
        ) from e


# --- FastAPI Dependency to Get Current User ---
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """A dependency to protect routes, returns the current authenticated user."""
    token = credentials.credentials
    print(f"🔍 Backend: Received token: {token[:20]}...")

    payload = verify_token(token)
    print(f"🔍 Backend: Token payload: {payload}")

    email: str = payload.get("sub")
    print(f"🔍 Backend: Looking for email: '{email}'")

    if email is None:
        print("❌ Backend: No email in token payload")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload."
        )

    # Get database session for user lookup
    try:
        db_generator = get_db()
        db_session = next(db_generator)
        print("🔍 Backend: Got database session")
    except Exception as e:
        print(f"❌ Backend: Failed to get database session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database connection failed"
        )

    user = get_user_by_email(email, db_session)
    print(f"🔍 Backend: get_user_by_email returned: {user}")

    # Close database session
    try:
        db_session.close()
    except:
        pass

    if user is None:
        print(f"❌ Backend: User not found for email: '{email}'")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found."
        )

    print(f"✅ Backend: User found successfully: {user['email']}")
    return user