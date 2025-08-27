from sqlalchemy import Column, String, Boolean
from app.models.base import BaseModel

class MarketingEmail(BaseModel):
    """
    Marketing email model for collecting email addresses from landing page.
    
    This model stores email addresses collected from marketing landing pages
    for future promotional campaigns and app launch notifications.
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    """
    __tablename__ = "marketing_emails"

    email = Column(String, unique=True, index=True, nullable=False)
    source = Column(String, nullable=True)  # e.g., "landing_page", "social_media", etc.
    is_active = Column(Boolean, default=True)
    notes = Column(String, nullable=True)  # Additional notes or tags

    def __repr__(self):
        """
        String representation of the MarketingEmail instance.
        
        Returns:
            str: String representation with class name, id, and email
        """
        return f"<MarketingEmail(id={self.id}, email={self.email}, source={self.source})>"

    def to_dict(self):
        """
        Convert MarketingEmail instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing marketing email fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        marketing_email_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "email": self.email,
            "source": self.source,
            "is_active": self.is_active,
            "notes": self.notes,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return marketing_email_dict
