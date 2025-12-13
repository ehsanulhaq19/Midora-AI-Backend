from sqlalchemy import Column, Integer, ForeignKey, Numeric, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class UserCredits(BaseModel):
    """
    User Credits model for tracking user credit balances.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Tracks available and used credits for users based on their subscriptions.
    """
    __tablename__ = "user_credits"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    credits_available = Column(Numeric(20, 2), nullable=False, default=0.0)
    credits_used = Column(Numeric(20, 2), nullable=False, default=0.0)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

    user = relationship("User", back_populates="user_credits")
    subscription = relationship("Subscription", back_populates="user_credits")

    def __repr__(self):
        """
        String representation of the UserCredits instance.
        
        Returns:
            str: String representation with class name, id, and user_id
        """
        return f"<UserCredits(id={self.id}, user_id={self.user_id}, credits_available={self.credits_available}, credits_used={self.credits_used})>"

    def to_dict(self):
        """
        Convert UserCredits instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing user credits fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        user_credits_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "subscription_id": self.subscription_id,
            "credits_available": float(self.credits_available) if self.credits_available else 0.0,
            "credits_used": float(self.credits_used) if self.credits_used else 0.0,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return user_credits_dict

