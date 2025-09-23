from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

# SSO Provider constants
SSO_PROVIDER_GOOGLE = "google"
SSO_PROVIDER_MICROSOFT = "microsoft"
SSO_PROVIDER_GITHUB = "github"

class SSOProvider(BaseModel):
    """
    SSO Provider model for storing user SSO provider information.
    
    This model stores the relationship between users and their SSO providers,
    including provider-specific identifiers and metadata.
    """
    __tablename__ = "sso_providers"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(String(50), nullable=False, index=True)
    provider_user_id = Column(String(255), nullable=False, index=True)
    email = Column(String, nullable=False, index=True)
    name = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    picture_url = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    provider_metadata = Column(JSON, nullable=True)

    # Relationships
    user = relationship("User", back_populates="sso_providers")

    def __repr__(self):
        """
        String representation of the SSOProvider instance.
        
        Returns:
            str: String representation with class name, id, provider, and email
        """
        return f"<SSOProvider(id={self.id}, provider={self.provider}, email={self.email})>"

    def to_dict(self):
        """
        Convert SSOProvider instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing SSO provider fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        sso_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "provider": self.provider,
            "provider_user_id": self.provider_user_id,
            "email": self.email,
            "name": self.name,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "picture_url": self.picture_url,
            "is_active": self.is_active,
            "provider_metadata": self.provider_metadata,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return sso_dict
