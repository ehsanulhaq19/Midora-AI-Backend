from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.user import User
from app.services.uuid_service import uuid_service

class RoleRepository:
    """
    Repository class for handling role-related database operations.
    
    This repository provides methods for creating, reading, updating, and deleting
    roles and user-role relationships in the database.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the RoleRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_role(self, name: str, description: str = None) -> Role:
        """
        Create a new role in the database.
        
        Args:
            name: Role name
            description: Role description (optional)
            
        Returns:
            Role: Created role instance
        """
        role = Role(name=name, description=description)
        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        return role

    def get_role_by_id(self, role_id: int) -> Optional[Role]:
        """
        Get role by ID.
        
        Args:
            role_id: Role ID
            
        Returns:
            Optional[Role]: Role instance if found, None otherwise
        """
        return self.db.query(Role).filter(Role.id == role_id).first()

    def get_role_by_uuid(self, role_uuid: str) -> Optional[Role]:
        """
        Get role by UUID.
        
        Args:
            role_uuid: Role UUID
            
        Returns:
            Optional[Role]: Role instance if found, None otherwise
        """
        return self.db.query(Role).filter(Role.uuid == role_uuid).first()

    def get_role_by_name(self, name: str) -> Optional[Role]:
        """
        Get role by name.
        
        Args:
            name: Role name
            
        Returns:
            Optional[Role]: Role instance if found, None otherwise
        """
        return self.db.query(Role).filter(Role.name == name).first()

    def get_all_roles(self) -> List[Role]:
        """
        Get all active roles.
        
        Returns:
            List[Role]: List of all active roles
        """
        return self.db.query(Role).filter(Role.is_active == True).all()

    def update_role(self, role_id: int, name: str = None, description: str = None, is_active: bool = None) -> Optional[Role]:
        """
        Update role information.
        
        Args:
            role_id: Role ID
            name: New role name (optional)
            description: New role description (optional)
            is_active: New active status (optional)
            
        Returns:
            Optional[Role]: Updated role instance if found, None otherwise
        """
        role = self.get_role_by_id(role_id)
        if not role:
            return None
        
        if name is not None:
            role.name = name
        if description is not None:
            role.description = description
        if is_active is not None:
            role.is_active = is_active
        
        self.db.commit()
        self.db.refresh(role)
        return role

    def delete_role(self, role_id: int) -> bool:
        """
        Delete a role (soft delete by setting is_active to False).
        
        Args:
            role_id: Role ID
            
        Returns:
            bool: True if role was deleted, False otherwise
        """
        role = self.get_role_by_id(role_id)
        if not role:
            return False
        
        role.is_active = False
        self.db.commit()
        return True

    def assign_role_to_user(self, user_id: int, role_id: int) -> Optional[UserRole]:
        """
        Assign a role to a user.
        
        Args:
            user_id: User ID
            role_id: Role ID
            
        Returns:
            Optional[UserRole]: UserRole instance if created, None if already exists
        """
        # Check if role is already assigned to user
        existing_user_role = self.db.query(UserRole).filter(
            and_(UserRole.user_id == user_id, UserRole.role_id == role_id)
        ).first()
        
        if existing_user_role:
            return None
        
        user_role = UserRole(user_id=user_id, role_id=role_id)
        self.db.add(user_role)
        self.db.commit()
        self.db.refresh(user_role)
        return user_role

    def remove_role_from_user(self, user_id: int, role_id: int) -> bool:
        """
        Remove a role from a user.
        
        Args:
            user_id: User ID
            role_id: Role ID
            
        Returns:
            bool: True if role was removed, False otherwise
        """
        user_role = self.db.query(UserRole).filter(
            and_(UserRole.user_id == user_id, UserRole.role_id == role_id)
        ).first()
        
        if not user_role:
            return False
        
        self.db.delete(user_role)
        self.db.commit()
        return True

    def get_user_roles(self, user_id: int) -> List[Role]:
        """
        Get all roles assigned to a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List[Role]: List of roles assigned to the user
        """
        return self.db.query(Role).join(UserRole).filter(
            and_(UserRole.user_id == user_id, Role.is_active == True)
        ).all()

    def get_user_role_names(self, user_id: int) -> List[str]:
        """
        Get role names assigned to a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List[str]: List of role names assigned to the user
        """
        roles = self.get_user_roles(user_id)
        return [role.name for role in roles]

    def user_has_role(self, user_id: int, role_name: str) -> bool:
        """
        Check if a user has a specific role.
        
        Args:
            user_id: User ID
            role_name: Role name to check
            
        Returns:
            bool: True if user has the role, False otherwise
        """
        role = self.db.query(Role).join(UserRole).filter(
            and_(
                UserRole.user_id == user_id,
                Role.name == role_name,
                Role.is_active == True
            )
        ).first()
        
        return role is not None

    def get_users_with_role(self, role_name: str) -> List[User]:
        """
        Get all users who have a specific role.
        
        Args:
            role_name: Role name
            
        Returns:
            List[User]: List of users with the specified role
        """
        return self.db.query(User).join(UserRole).join(Role).filter(
            and_(Role.name == role_name, Role.is_active == True)
        ).all() 