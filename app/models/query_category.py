from sqlalchemy import Column, String
from app.models.base import BaseModel


class QueryCategory(BaseModel):
    """
    Query Category model representing different types of queries.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains category-specific fields like name.
    """
    __tablename__ = "query_categories"

    name = Column(String, unique=True, index=True, nullable=False)

    def __repr__(self):
        """
        String representation of the QueryCategory instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<QueryCategory(id={self.id}, name={self.name})>"

    def to_dict(self):
        """
        Convert QueryCategory instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing category fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        category_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return category_dict
