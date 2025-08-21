from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
import uuid

Base = declarative_base()

class BaseModel(Base):
    """
    Base model class that provides common fields for all models.
    
    This abstract base class includes:
    - id: Primary key integer field
    - uuid: Unique identifier string field
    - created_at: Timestamp for when the record was created
    - updated_at: Timestamp for when the record was last updated
    """
    __abstract__ = True

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, nullable=False, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        """
        String representation of the model instance.
        
        Returns:
            str: String representation with class name and id
        """
        return f"<{self.__class__.__name__}(id={self.id}, uuid={self.uuid})>"

    def to_dict(self):
        """
        Convert model instance to dictionary representation.
        
        Returns:
            dict: Dictionary containing model fields with both original and encoded UUID
        """
        from app.services.uuid_service import uuid_service
        return {
            "id": self.id,
            "uuid": self.uuid,
            "encoded_uuid": uuid_service.encode_uuid(self.uuid) if self.uuid else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        } 