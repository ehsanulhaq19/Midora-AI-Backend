from sqlalchemy.orm import Session
from app.models.verify_token import VerifyToken
from app.models.user import User
from typing import Optional
from datetime import datetime, timedelta
import random
import string

class OTPRepository:
    """
    Repository class for OTP and verification token operations.
    
    This repository handles all database interactions for OTP generation,
    verification token management, and token validation.
    """
    
    def __init__(self, db: Session):
        """
        Initialize OTPRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def generate_otp_code(self, length: int = 6) -> str:
        """
        Generate a random OTP code.
        
        Args:
            length: Length of the OTP code (default: 6)
            
        Returns:
            str: Random OTP code
        """
        return ''.join(random.choices(string.digits, k=length))

    def create_verify_token(self, user_id: int, otp_code: str, token_type: int, expiry_hours: int = 1) -> VerifyToken:
        """
        Create a new verification token.
        
        Args:
            user_id: User's internal ID
            otp_code: OTP code for verification
            token_type: Type of verification token
            expiry_hours: Token expiry time in hours (default: 1)
            
        Returns:
            VerifyToken: Created verification token
        """
        expiry_datetime = datetime.utcnow() + timedelta(hours=expiry_hours)
        
        db_verify_token = VerifyToken(
            user_id=user_id,
            otp_code=otp_code,
            expiry_datetime=expiry_datetime.isoformat(),
            type=str(token_type),
            is_valid=True
        )
        
        self.db.add(db_verify_token)
        self.db.commit()
        self.db.refresh(db_verify_token)
        return db_verify_token

    def get_valid_verify_token(self, user_id: int, otp_code: str, token_type: int) -> Optional[VerifyToken]:
        """
        Get a valid verification token.
        
        Args:
            user_id: User's internal ID
            otp_code: OTP code to verify
            token_type: Type of verification token
            
        Returns:
            Optional[VerifyToken]: Valid verification token if found, None otherwise
        """
        return self.db.query(VerifyToken).filter(
            VerifyToken.user_id == user_id,
            VerifyToken.otp_code == otp_code,
            VerifyToken.type == str(token_type),
            VerifyToken.is_valid == True,
            VerifyToken.expiry_datetime > datetime.utcnow().isoformat()
        ).first()

    def invalidate_verify_token(self, token_id: int) -> bool:
        """
        Mark a verification token as invalid.
        
        Args:
            token_id: Token's internal ID
            
        Returns:
            bool: True if token invalidated successfully, False otherwise
        """
        token = self.db.query(VerifyToken).filter(VerifyToken.id == token_id).first()
        if token:
            token.is_valid = False
            self.db.commit()
            return True
        return False

    def invalidate_user_tokens_by_type(self, user_id: int, token_type: int) -> bool:
        """
        Invalidate all tokens of a specific type for a user.
        
        Args:
            user_id: User's internal ID
            token_type: Type of verification token
            
        Returns:
            bool: True if tokens invalidated successfully, False otherwise
        """
        tokens = self.db.query(VerifyToken).filter(
            VerifyToken.user_id == user_id,
            VerifyToken.type == str(token_type),
            VerifyToken.is_valid == True
        ).all()
        
        for token in tokens:
            token.is_valid = False
        
        self.db.commit()
        return True
