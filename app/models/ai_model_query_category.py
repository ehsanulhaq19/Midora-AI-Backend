from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint, SmallInteger
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class AiModelQueryCategory(BaseModel):
    """
    AI Model Query Category model representing the relationship between AI models and query categories.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains relationship fields between AI models, query categories, and service providers.
    Includes ranking information for both AI providers and models within specific query categories.
    """
    __tablename__ = "ai_model_query_categories"

    ai_model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=False)
    query_category_id = Column(Integer, ForeignKey("query_categories.id"), nullable=False)
    ai_service_provider_id = Column(Integer, ForeignKey("ai_service_providers.id"))
    
    ai_provider_max_rank = Column(SmallInteger, default=0)
    ai_provider_min_rank = Column(SmallInteger, default=0)
    ai_model_max_rank = Column(SmallInteger, default=0)
    ai_model_min_rank = Column(SmallInteger, default=0)

    # Relationships
    ai_model = relationship("AiModel")
    query_category = relationship("QueryCategory")
    ai_service_provider = relationship("AiServiceProvider")

    # Unique constraint to prevent duplicate relationships
    __table_args__ = (
        UniqueConstraint('ai_model_id', 'query_category_id', 'ai_service_provider_id', name='unique_ai_model_query_category_provider'),
    )

    def __repr__(self):
        """
        String representation of the AiModelQueryCategory instance.
        
        Returns:
            str: String representation with class name, id, ai_model_id, query_category_id, and ai_service_provider_id
        """
        return f"<AiModelQueryCategory(id={self.id}, ai_model_id={self.ai_model_id}, query_category_id={self.query_category_id}, ai_service_provider_id={self.ai_service_provider_id})>"

    def to_dict(self):
        """
        Convert AiModelQueryCategory instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing relationship fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        relationship_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "ai_model_id": self.ai_model_id,
            "query_category_id": self.query_category_id,
            "ai_service_provider_id": self.ai_service_provider_id,
            "ai_provider_max_rank": self.ai_provider_max_rank,
            "ai_provider_min_rank": self.ai_provider_min_rank,
            "ai_model_max_rank": self.ai_model_max_rank,
            "ai_model_min_rank": self.ai_model_min_rank,
            "ai_model_uuid": self.ai_model.uuid if self.ai_model else None,
            "ai_model_encoded_uuid": self.ai_model.encoded_uuid if self.ai_model else None,
            "query_category_uuid": self.query_category.uuid if self.query_category else None,
            "query_category_encoded_uuid": self.query_category.encoded_uuid if self.query_category else None,
            "ai_service_provider_uuid": self.ai_service_provider.uuid if self.ai_service_provider else None,
            "ai_service_provider_encoded_uuid": self.ai_service_provider.encoded_uuid if self.ai_service_provider else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return relationship_dict
