from sqlalchemy import Column, String, Float, Boolean, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.core.config import settings


class AiModel(BaseModel):
    """
    AI Model model representing different AI models from various providers.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains model-specific fields like name, capability, costs, and provider information.
    """
    __tablename__ = "ai_models"

    model_name = Column(String, unique=True, index=True, nullable=False)
    capability = Column(String, nullable=False)
    input_cost_per_million = Column(String, nullable=False)  # Using String to handle "Check Official API Pricing"
    output_cost_per_million = Column(String, nullable=False)  # Using String to handle "Check Official API Pricing"
    provider = Column(String, nullable=False)
    api_model_name = Column(String, nullable=False)
    generation_category = Column(JSON, nullable=False)  # Array of capabilities like ["text", "multimodal"]
    image_path = Column(String, nullable=True)
    is_fallback_model = Column(Boolean, default=False, nullable=False)
    is_default_model = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Foreign key to AI service provider
    service_provider_id = Column(Integer, ForeignKey("ai_service_providers.id"), nullable=False)
    
    # Relationship with AI service provider
    service_provider = relationship("AiServiceProvider", back_populates="ai_models")
    ai_model_estimates = relationship("AiModelEstimate", back_populates="ai_model")

    def __repr__(self):
        """
        String representation of the AiModel instance.
        
        Returns:
            str: String representation with class name, id, and model name
        """
        return f"<AiModel(id={self.id}, model_name={self.model_name}, provider={self.provider})>"

    def to_dict(self):
        """
        Convert AiModel instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing model fields with both original and encoded UUID
        """
        app_url = settings.app_url
        base_dict = super().to_dict()
        model_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "model_name": self.model_name,
            "capability": self.capability,
            "input_cost_per_million": self.input_cost_per_million,
            "output_cost_per_million": self.output_cost_per_million,
            "provider": self.provider,
            "api_model_name": self.api_model_name,
            # "generation_category": self.generation_category,
            "image_path": f"{app_url}/public{self.image_path}",
            "is_fallback_model": self.is_fallback_model,
            "is_default_model": self.is_default_model,
            "is_active": self.is_active,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return model_dict
