from sqlalchemy import Column, String, Boolean, SmallInteger, JSON, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

# User type constants
USER_TYPE_USER = 1
USER_TYPE_BOT = 2

class User(BaseModel):
    """
    User model representing application users.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains user-specific fields like email, username, and authentication data.
    """
    __tablename__ = "users"

    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_onboarded = Column(Boolean, default=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    access_token_hash = Column(String, nullable=True)
    refresh_token_hash = Column(String, nullable=True)
    access_token_expires_at = Column(String, nullable=True)
    refresh_token_expires_at = Column(String, nullable=True)
    user_type = Column(SmallInteger, default=USER_TYPE_USER, nullable=True)
    meta_data = Column(JSON, nullable=True)
    profile_picture = Column(String, nullable=True)
    language = Column(String, nullable=True)

    verify_tokens = relationship("VerifyToken", back_populates="user")
    user_roles = relationship("UserRole", back_populates="user")
    query_usages = relationship("QueryUsage", back_populates="user")
    sso_providers = relationship("SSOProvider", back_populates="user")
    files = relationship("File", back_populates="user")
    subscriptions = relationship("Subscription", back_populates="user")
    payments = relationship("Payment", back_populates="user")
    subscription_history = relationship("SubscriptionHistory", back_populates="user")
    user_credits = relationship("UserCredits", back_populates="user")
    invoice_subscriptions = relationship("InvoiceSubscription", back_populates="user")
    user_payment_methods = relationship("UserPaymentMethod", back_populates="user")

    def __repr__(self):
        """
        String representation of the User instance.
        
        Returns:
            str: String representation with class name, id, and email
        """
        return f"<User(id={self.id}, email={self.email}, username={self.username})>"

    def to_dict(self):
        """
        Convert User instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing user fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        # Convert user_type to string representation
        user_type_str = "user" if self.user_type == USER_TYPE_USER else "bot" if self.user_type == USER_TYPE_BOT else "user"
        
        user_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "email": self.email,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "is_onboarded": self.is_onboarded,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "user_type": user_type_str,
            "meta_data": self.meta_data,
            "profile_picture": self.profile_picture,
            "language": self.language,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return user_dict