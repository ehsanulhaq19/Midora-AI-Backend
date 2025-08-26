from sqlalchemy import Column, String, Boolean, ForeignKey, Integer
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

VERIFY_TOKEN_TYPES = {
    "REGISTRATION": 1,
    "FORGOT_PASSWORD": 2
}

class VerifyToken(BaseModel):
    """
    VerifyToken model for handling OTP verification tokens.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains token-specific fields for OTP verification and user relationships.
    """
    __tablename__ = "verify_tokens"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    otp_code = Column(String, nullable=False)
    expiry_datetime = Column(String, nullable=False)
    is_valid = Column(Boolean, default=True)
    type = Column(String, nullable=False)

    user = relationship("User", back_populates="verify_tokens")

    def __repr__(self):
        """
        String representation of the VerifyToken instance.
        
        Returns:
            str: String representation with class name, id, and user_id
        """
        return f"<VerifyToken(id={self.id}, user_id={self.user_id}, type={self.type})>"

    def to_dict(self):
        """
        Convert VerifyToken instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing token fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        token_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "otp_code": self.otp_code,
            "expiry_datetime": self.expiry_datetime,
            "is_valid": self.is_valid,
            "type": self.type,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return token_dict 