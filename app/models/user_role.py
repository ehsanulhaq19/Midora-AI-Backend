from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class UserRole(BaseModel):
    """
    UserRole model representing the many-to-many relationship between users and roles.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Links users with their assigned roles through foreign key relationships.
    """
    __tablename__ = "user_roles"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)

    # Relationships
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")

    def __repr__(self):
        """
        String representation of the UserRole instance.
        
        Returns:
            str: String representation with class name, id, user_id, and role_id
        """
        return f"<UserRole(id={self.id}, user_id={self.user_id}, role_id={self.role_id})>"

    def to_dict(self):
        """
        Convert UserRole instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing user role fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        user_role_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "role_id": self.role_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return user_role_dict 