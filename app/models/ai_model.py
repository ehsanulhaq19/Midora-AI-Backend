from sqlalchemy import Column, String, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.core.config import settings


class AiModel(BaseModel):
    __tablename__ = "ai_models"

    model_name = Column(String, unique=True, index=True, nullable=False)
    input_cost_per_million = Column(String, nullable=False)
    output_cost_per_million = Column(String, nullable=False)
    provider = Column(String, nullable=False)
    api_model_name = Column(String, nullable=False)
    image_path = Column(String, nullable=True)
    is_fallback_model = Column(Boolean, default=False, nullable=False)
    is_default_model = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    service_provider_id = Column(Integer, ForeignKey("ai_service_providers.id"), nullable=False)
    service_provider = relationship("AiServiceProvider", back_populates="ai_models")
    ai_model_estimates = relationship("AiModelEstimate", back_populates="ai_model")
    query_usages = relationship("QueryUsage", back_populates="ai_model")

    def __repr__(self):
        return f"<AiModel(id={self.id}, model_name={self.model_name}, provider={self.provider})>"

    def to_dict(self):
        app_url = settings.app_url
        base_dict = super().to_dict()
        
        output_cost = float(self.output_cost_per_million) if self.output_cost_per_million else 0.0
        model_type = "low"
        if output_cost > 5:
            model_type = "high"
        elif output_cost > 1:
            model_type = "medium"
        
        model_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "model_name": self.model_name,
            "input_cost_per_million": self.input_cost_per_million,
            "output_cost_per_million": self.output_cost_per_million,
            "provider": self.provider,
            "api_model_name": self.api_model_name,
            "image_path": f"{app_url}/public{self.image_path}",
            "is_fallback_model": self.is_fallback_model,
            "is_default_model": self.is_default_model,
            "is_active": self.is_active,
            "model_type": model_type,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return model_dict
