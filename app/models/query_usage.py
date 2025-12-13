from sqlalchemy import Column, String, SmallInteger, Float, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

# Status constants
STATUS_PENDING = 0
STATUS_SUCCESS = 1
STATUS_FAILURE = 2
STATUS_DECLINED = 3

# Model selection type constants
MODEL_SELECTION_AUTO = 0
MODEL_SELECTION_MANUAL = 1

class QueryUsage(BaseModel):
    """
    Query usage model for tracking token usage in AI content generation.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Tracks input/output tokens, cost, credits, and generation metadata.
    """
    __tablename__ = "query_usage"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    input_message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    output_message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    input_tokens_count = Column(SmallInteger, nullable=False, default=0)
    output_tokens_count = Column(SmallInteger, nullable=False, default=0)
    extra_input_tokens_count = Column(SmallInteger, nullable=True, default=0)
    extra_output_tokens_count = Column(SmallInteger, nullable=True, default=0)
    status = Column(SmallInteger, nullable=False, default=STATUS_PENDING)
    selected_model = Column(String, nullable=True)
    selected_provider = Column(String, nullable=True)
    query_category = Column(String, nullable=True)
    model_selection_type = Column(SmallInteger, nullable=False, default=MODEL_SELECTION_AUTO)
    ai_model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=True)
    cost = Column(Numeric(20, 6), nullable=True, default=0.0)
    credits = Column(Numeric(20, 6), nullable=True, default=0.0)
    extra_cost = Column(Numeric(20, 6), nullable=True, default=0.0)
    extra_credits = Column(Numeric(20, 6), nullable=True, default=0.0)
    total_cost = Column(Numeric(20, 6), nullable=True, default=0.0)
    total_credits = Column(Numeric(20, 6), nullable=True, default=0.0)

    # Relationships
    user = relationship("User", back_populates="query_usages")
    subscription = relationship("Subscription", back_populates="query_usages")
    input_message = relationship("Message", foreign_keys=[input_message_id], back_populates="input_query_usages")
    output_message = relationship("Message", foreign_keys=[output_message_id], back_populates="output_query_usages")
    ai_model = relationship("AiModel", back_populates="query_usages")

    def __repr__(self):
        """
        String representation of the QueryUsage instance.
        
        Returns:
            str: String representation with class name, id, and user_id
        """
        return f"<QueryUsage(id={self.id}, user_id={self.user_id}, status={self.status})>"

    def to_dict(self):
        """
        Convert QueryUsage instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing query usage fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        # Convert status to string representation
        status_map = {
            STATUS_PENDING: "pending",
            STATUS_SUCCESS: "success", 
            STATUS_FAILURE: "failure",
            STATUS_DECLINED: "declined"
        }
        status_str = status_map.get(self.status, "pending")
        
        # Convert model selection type to string representation
        selection_type_map = {
            MODEL_SELECTION_AUTO: "auto",
            MODEL_SELECTION_MANUAL: "manual"
        }
        selection_type_str = selection_type_map.get(self.model_selection_type, "auto")
        
        query_usage_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "subscription_id": self.subscription_id,
            "input_message_id": self.input_message_id,
            "output_message_id": self.output_message_id,
            "input_tokens_count": self.input_tokens_count,
            "output_tokens_count": self.output_tokens_count,
            "extra_input_tokens_count": self.extra_input_tokens_count,
            "extra_output_tokens_count": self.extra_output_tokens_count,
            "status": status_str,
            "selected_model": self.selected_model,
            "selected_provider": self.selected_provider,
            "query_category": self.query_category,
            "model_selection_type": selection_type_str,
            "ai_model_id": self.ai_model_id,
            "cost": float(self.cost) if self.cost else 0.0,
            "credits": float(self.credits) if self.credits else 0.0,
            "extra_cost": float(self.extra_cost) if self.extra_cost else 0.0,
            "extra_credits": float(self.extra_credits) if self.extra_credits else 0.0,
            "total_cost": float(self.total_cost) if self.total_cost else 0.0,
            "total_credits": float(self.total_credits) if self.total_credits else 0.0,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return query_usage_dict
