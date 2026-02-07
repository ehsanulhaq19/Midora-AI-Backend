from sqlalchemy import Column, String, Boolean, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.core.config import settings

class AiServiceProvider(BaseModel):
    """
    AI Service Provider model representing different AI service providers.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains provider-specific fields like name, API key, system prompt, image path, and activation status.
    """
    __tablename__ = "ai_service_providers"

    name = Column(String, unique=True, index=True, nullable=False)
    api_key = Column(String, nullable=False)
    system_prompt = Column(Text, nullable=True, default=None)
    image_path = Column(String, nullable=True, default=None)
    is_active = Column(Boolean, default=True, nullable=True)

    # Relationship with AI models
    ai_models = relationship("AiModel", back_populates="service_provider")

    def __repr__(self):
        """
        String representation of the AiServiceProvider instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<AiServiceProvider(id={self.id}, name={self.name})>"

    def to_dict(self):
        """
        Convert AiServiceProvider instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing provider fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        app_url = settings.app_url
        provider_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "api_key": self.api_key,
            "system_prompt": self.system_prompt,
            "image_path": f"{app_url}/public{self.image_path}",
            "is_active": self.is_active,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return provider_dict
