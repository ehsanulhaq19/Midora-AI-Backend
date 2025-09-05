from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.role_service import RoleService
from app.schemas.role import (
    RoleCreate,
    RoleResponse,
    RoleListResponse,
    UserRoleAssign,
    UserRoleResponse
)
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_ADMIN_ACCESS_REQUIRED
)
from app.utils.response_handler import create_legacy_error_response as create_error_response

router = APIRouter()
security = HTTPBearer()

@router.post("/", response_model=RoleResponse)
async def create_role(
    role_data: RoleCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new role.
    
    Only admin users can create roles.
    
    Args:
        role_data: Role creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        RoleResponse: Created role details
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to create roles",
                    "status_code": 403,
                    "error_id": "ROLE_CREATE_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.create_role(
        name=role_data.name,
        description=role_data.description
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.get("/", response_model=RoleListResponse)
async def get_all_roles(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all active roles.
    
    Only admin users can view all roles.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        RoleListResponse: List of all active roles
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to view all roles",
                    "status_code": 403,
                    "error_id": "ROLE_GET_ALL_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.get_all_roles()
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return {"roles": result["data"]}

@router.get("/{role_uuid}", response_model=RoleResponse)
async def get_role(
    role_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific role by UUID.
    
    Only admin users can view role details.
    
    Args:
        role_uuid: Encoded UUID of the role
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        RoleResponse: Role details
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to view role details",
                    "status_code": 403,
                    "error_id": "ROLE_GET_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.get_role_by_encoded_uuid(role_uuid)
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.post("/assign", response_model=UserRoleResponse)
async def assign_role_to_user(
    user_role_data: UserRoleAssign,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Assign a role to a user.
    
    Only admin users can assign roles to users.
    
    Args:
        user_role_data: User-role assignment data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        UserRoleResponse: Assignment result
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to assign roles",
                    "status_code": 403,
                    "error_id": "ROLE_ASSIGN_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.assign_role_to_user(
        user_encoded_uuid=user_role_data.user_uuid,
        role_encoded_uuid=user_role_data.role_uuid
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.delete("/remove")
async def remove_role_from_user(
    user_uuid: str,
    role_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Remove a role from a user.
    
    Only admin users can remove roles from users.
    
    Args:
        user_uuid: Encoded UUID of the user
        role_uuid: Encoded UUID of the role
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        dict: Removal result
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to remove roles",
                    "status_code": 403,
                    "error_id": "ROLE_REMOVE_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.remove_role_from_user(
        user_encoded_uuid=user_uuid,
        role_encoded_uuid=role_uuid
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.get("/user/{user_uuid}", response_model=UserRoleResponse)
async def get_user_roles(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all roles assigned to a user.
    
    Only admin users can view user roles.
    
    Args:
        user_uuid: Encoded UUID of the user
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        UserRoleResponse: User roles information
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to view user roles",
                    "status_code": 403,
                    "error_id": "ROLE_GET_USER_001"
                }
            }
        )
    
    role_service = RoleService(db)
    result = role_service.get_user_roles(user_uuid)
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"] 