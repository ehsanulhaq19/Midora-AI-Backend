from typing import List, Optional, Dict, Any, Union
from sqlalchemy.orm import Session
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.services.uuid_service import uuid_service
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_ROLE_NOT_FOUND,
    ERROR_USER_NOT_FOUND,
    ERROR_ROLE_ALREADY_ASSIGNED,
    ERROR_ROLE_ASSIGNMENT_FAILED,
    ERROR_ROLE_REMOVAL_FAILED,
    ERROR_INVALID_ENCODED_UUID
)

class RoleService:
    """
    Service class for handling role-related business logic.
    
    This service provides methods for managing roles and user-role relationships,
    including creating roles, assigning roles to users, and checking user permissions.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the RoleService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.role_repository = RoleRepository(db)
        self.user_repository = UserRepository(db)

    def create_role(self, name: str, description: str = None) -> Dict[str, Any]:
        """
        Create a new role.
        
        Args:
            name: Role name
            description: Role description (optional)
            
        Returns:
            dict: Success response with role data or error response
        """
        try:
            # Check if role already exists
            existing_role = self.role_repository.get_role_by_name(name)
            if existing_role:
                return create_error_response(
                    ERROR_ROLE_ALREADY_ASSIGNED,
                    custom_message=f"Role '{name}' already exists",
                    error_id="ROLE_CREATE_001"
                )
            
            role = self.role_repository.create_role(name=name, description=description)
            
            return {
                "success": True,
                "data": {
                    "uuid": uuid_service.encode_uuid(role.uuid),
                    "name": role.name,
                    "description": role.description,
                    "is_active": role.is_active,
                    "created_at": role.created_at.isoformat() if role.created_at else None,
                    "updated_at": role.updated_at.isoformat() if role.updated_at else None
                }
            }
        except Exception as e:
            return create_error_response(
                ERROR_ROLE_ASSIGNMENT_FAILED,
                custom_message=f"Failed to create role: {str(e)}",
                error_id="ROLE_CREATE_002"
            )

    def get_role_by_encoded_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get role by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the role
            
        Returns:
            dict: Success response with role data or error response
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
        except ValueError:
            return create_error_response(
                ERROR_INVALID_ENCODED_UUID,
                error_id="ROLE_GET_001"
            )
        
        role = self.role_repository.get_role_by_uuid(decoded_uuid)
        if not role:
            return create_error_response(
                ERROR_ROLE_NOT_FOUND,
                error_id="ROLE_GET_002"
            )
        
        return {
            "success": True,
            "data": {
                "uuid": uuid_service.encode_uuid(role.uuid),
                "name": role.name,
                "description": role.description,
                "is_active": role.is_active,
                "created_at": role.created_at.isoformat() if role.created_at else None,
                "updated_at": role.updated_at.isoformat() if role.updated_at else None
            }
        }

    def get_all_roles(self) -> Dict[str, Any]:
        """
        Get all active roles.
        
        Returns:
            dict: Success response with list of roles or error response
        """
        try:
            roles = self.role_repository.get_all_roles()
            
            roles_data = []
            for role in roles:
                roles_data.append({
                    "uuid": uuid_service.encode_uuid(role.uuid),
                    "name": role.name,
                    "description": role.description,
                    "is_active": role.is_active,
                    "created_at": role.created_at.isoformat() if role.created_at else None,
                    "updated_at": role.updated_at.isoformat() if role.updated_at else None
                })
            
            return {
                "success": True,
                "data": roles_data
            }
        except Exception as e:
            return create_error_response(
                ERROR_ROLE_ASSIGNMENT_FAILED,
                custom_message=f"Failed to fetch roles: {str(e)}",
                error_id="ROLE_GET_ALL_001"
            )

    def assign_role_to_user(self, user_encoded_uuid: str, role_encoded_uuid: str) -> Dict[str, Any]:
        """
        Assign a role to a user.
        
        Args:
            user_encoded_uuid: Encoded UUID of the user
            role_encoded_uuid: Encoded UUID of the role
            
        Returns:
            dict: Success response or error response
        """
        try:
            # Decode user UUID
            try:
                decoded_user_uuid = uuid_service.decode_uuid(user_encoded_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    error_id="ROLE_ASSIGN_001"
                )
            
            # Decode role UUID
            try:
                decoded_role_uuid = uuid_service.decode_uuid(role_encoded_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    error_id="ROLE_ASSIGN_002"
                )
            
            # Get user and role
            user = self.user_repository.get_user_by_uuid(decoded_user_uuid)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    error_id="ROLE_ASSIGN_003"
                )
            
            role = self.role_repository.get_role_by_uuid(decoded_role_uuid)
            if not role:
                return create_error_response(
                    ERROR_ROLE_NOT_FOUND,
                    error_id="ROLE_ASSIGN_004"
                )
            
            # Assign role to user
            user_role = self.role_repository.assign_role_to_user(user.id, role.id)
            if not user_role:
                return create_error_response(
                    ERROR_ROLE_ALREADY_ASSIGNED,
                    custom_message=f"User already has role '{role.name}'",
                    error_id="ROLE_ASSIGN_005"
                )
            
            return {
                "success": True,
                "data": {
                    "message": f"Role '{role.name}' assigned to user successfully",
                    "user_uuid": user_encoded_uuid,
                    "role_uuid": role_encoded_uuid
                }
            }
        except Exception as e:
            return create_error_response(
                ERROR_ROLE_ASSIGNMENT_FAILED,
                custom_message=f"Failed to assign role: {str(e)}",
                error_id="ROLE_ASSIGN_006"
            )

    def remove_role_from_user(self, user_encoded_uuid: str, role_encoded_uuid: str) -> Dict[str, Any]:
        """
        Remove a role from a user.
        
        Args:
            user_encoded_uuid: Encoded UUID of the user
            role_encoded_uuid: Encoded UUID of the role
            
        Returns:
            dict: Success response or error response
        """
        try:
            # Decode user UUID
            try:
                decoded_user_uuid = uuid_service.decode_uuid(user_encoded_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    error_id="ROLE_REMOVE_001"
                )
            
            # Decode role UUID
            try:
                decoded_role_uuid = uuid_service.decode_uuid(role_encoded_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    error_id="ROLE_REMOVE_002"
                )
            
            # Get user and role
            user = self.user_repository.get_user_by_uuid(decoded_user_uuid)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    error_id="ROLE_REMOVE_003"
                )
            
            role = self.role_repository.get_role_by_uuid(decoded_role_uuid)
            if not role:
                return create_error_response(
                    ERROR_ROLE_NOT_FOUND,
                    error_id="ROLE_REMOVE_004"
                )
            
            # Remove role from user
            success = self.role_repository.remove_role_from_user(user.id, role.id)
            if not success:
                return create_error_response(
                    ERROR_ROLE_REMOVAL_FAILED,
                    custom_message=f"User does not have role '{role.name}'",
                    error_id="ROLE_REMOVE_005"
                )
            
            return {
                "success": True,
                "data": {
                    "message": f"Role '{role.name}' removed from user successfully",
                    "user_uuid": user_encoded_uuid,
                    "role_uuid": role_encoded_uuid
                }
            }
        except Exception as e:
            return create_error_response(
                ERROR_ROLE_REMOVAL_FAILED,
                custom_message=f"Failed to remove role: {str(e)}",
                error_id="ROLE_REMOVE_006"
            )

    def get_user_roles(self, user_encoded_uuid: str) -> Dict[str, Any]:
        """
        Get all roles assigned to a user.
        
        Args:
            user_encoded_uuid: Encoded UUID of the user
            
        Returns:
            dict: Success response with user roles or error response
        """
        try:
            # Decode user UUID
            try:
                decoded_user_uuid = uuid_service.decode_uuid(user_encoded_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    error_id="ROLE_GET_USER_001"
                )
            
            # Get user
            user = self.user_repository.get_user_by_uuid(decoded_user_uuid)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    error_id="ROLE_GET_USER_002"
                )
            
            # Get user roles
            roles = self.role_repository.get_user_roles(user.id)
            
            roles_data = []
            for role in roles:
                roles_data.append({
                    "uuid": uuid_service.encode_uuid(role.uuid),
                    "name": role.name,
                    "description": role.description,
                    "is_active": role.is_active,
                    "created_at": role.created_at.isoformat() if role.created_at else None,
                    "updated_at": role.updated_at.isoformat() if role.updated_at else None
                })
            
            return {
                "success": True,
                "data": {
                    "user_uuid": user_encoded_uuid,
                    "roles": roles_data
                }
            }
        except Exception as e:
            return create_error_response(
                ERROR_ROLE_ASSIGNMENT_FAILED,
                custom_message=f"Failed to fetch user roles: {str(e)}",
                error_id="ROLE_GET_USER_003"
            )

    def user_has_role(self, user_id: int, role_name: str) -> bool:
        """
        Check if a user has a specific role.
        
        Args:
            user_id: User ID
            role_name: Role name to check
            
        Returns:
            bool: True if user has the role, False otherwise
        """
        return self.role_repository.user_has_role(user_id, role_name)

    def user_has_admin_role(self, user_id: int) -> bool:
        """
        Check if a user has admin role.
        
        Args:
            user_id: User ID
            
        Returns:
            bool: True if user has admin role, False otherwise
        """
        return self.role_repository.user_has_role(user_id, "admin") 