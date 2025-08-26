from sqlalchemy import Column, String, Boolean
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Role(BaseModel):
    """
    Role model representing user roles in the system.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains role-specific fields like name, description, and active status.
    """
    __tablename__ = "roles"

    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    # Relationships
    user_roles = relationship("UserRole", back_populates="role")

    def __repr__(self):
        """
        String representation of the Role instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<Role(id={self.id}, name={self.name})>"

    def to_dict(self):
        """
        Convert Role instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing role fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        role_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return role_dict 