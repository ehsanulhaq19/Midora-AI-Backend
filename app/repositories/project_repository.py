from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, asc, func as sql_func
from app.models.project import Project
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProjectRepository:
    """
    Repository class for project-related database operations.
    
    This repository handles all database interactions for project management,
    including CRUD operations with soft delete support.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ProjectRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_project(self, name: str, created_by: int) -> Project:
        """
        Create a new project.
        
        Args:
            name: Name of the project
            created_by: ID of the user creating the project
            
        Returns:
            Project: Created project object
        """
        project = Project(
            name=name.strip(),
            created_by=created_by,
            deleted_at=None
        )
        self.db.add(project)
        self.db.flush()
        return project

    def get_project_by_uuid(self, project_uuid: str) -> Optional[Project]:
        """
        Get project by UUID (excluding soft deleted).
        
        Args:
            project_uuid: UUID of the project
            
        Returns:
            Optional[Project]: Project object if found, None otherwise
        """
        return self.db.query(Project).filter(
            and_(
                Project.uuid == project_uuid,
                Project.deleted_at.is_(None)
            )
        ).first()

    def get_project_by_id(self, project_id: int) -> Optional[Project]:
        """
        Get project by ID (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            
        Returns:
            Optional[Project]: Project object if found, None otherwise
        """
        return self.db.query(Project).filter(
            and_(
                Project.id == project_id,
                Project.deleted_at.is_(None)
            )
        ).first()

    def get_projects_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get projects for a specific user with pagination and ordering.
        Only returns non-deleted projects.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing projects data with pagination info
        """
        offset = (page - 1) * per_page
        
        projects_query = self.db.query(Project).filter(
            and_(
                Project.created_by == user_id,
                Project.deleted_at.is_(None)
            )
        )
        
        # Apply ordering
        projects_query = self._apply_ordering(projects_query, order_by)
        
        total = projects_query.count()
        projects = projects_query.offset(offset).limit(per_page).all()
        
        total_pages = (total + per_page - 1) // per_page
        
        return {
            "projects": projects,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    def check_user_is_creator(self, project_id: int, user_id: int) -> bool:
        """
        Check if user is the creator of a project.
        
        Args:
            project_id: ID of the project
            user_id: ID of the user
            
        Returns:
            bool: True if user is creator, False otherwise
        """
        project = self.get_project_by_id(project_id)
        return project and project.created_by == user_id

    def soft_delete_project(self, project_id: int) -> bool:
        """
        Soft delete a project by setting deleted_at timestamp.
        
        Args:
            project_id: ID of the project to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        project = self.get_project_by_id(project_id)
        if project:
            project.deleted_at = datetime.utcnow()
            return True
        return False

    def update_project_name(self, project_id: int, new_name: str) -> bool:
        """
        Update project name.
        
        Args:
            project_id: ID of the project
            new_name: New name for the project
            
        Returns:
            bool: True if update successful, False otherwise
        """
        project = self.get_project_by_id(project_id)
        if project:
            project.name = new_name.strip()
            return True
        return False

    def _apply_ordering(self, query, order_by: str):
        """
        Apply ordering to the query based on the order_by parameter.
        
        Args:
            query: SQLAlchemy query object
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Query with ordering applied
        """
        # Valid fields for ordering
        valid_fields = {
            "id": Project.id,
            "name": Project.name,
            "created_at": Project.created_at,
            "updated_at": Project.updated_at,
            "created_by": Project.created_by
        }
        
        # Determine sort direction and field
        if order_by.startswith("-"):
            field_name = order_by[1:]  # Remove the minus sign
            direction = desc
        else:
            field_name = order_by
            direction = asc
        
        # Validate field name
        if field_name not in valid_fields:
            # Default to created_at if invalid field
            field_name = "created_at"
            direction = desc
        
        # Apply ordering
        return query.order_by(direction(valid_fields[field_name]))

