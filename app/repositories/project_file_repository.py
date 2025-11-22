from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from app.models.project_file import ProjectFile
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProjectFileRepository:
    """
    Repository class for project file relationship database operations.
    
    This repository handles all database interactions for project-file relationships,
    including CRUD operations with soft delete support.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ProjectFileRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_project_file(self, project_id: int, file_id: int) -> ProjectFile:
        """
        Create a new project file relationship.
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            ProjectFile: Created project file object
        """
        project_file = ProjectFile(
            project_id=project_id,
            file_id=file_id,
            deleted_at=None
        )
        self.db.add(project_file)
        self.db.flush()
        return project_file

    def get_project_file(self, project_id: int, file_id: int) -> Optional[ProjectFile]:
        """
        Get project file relationship by project and file IDs (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            Optional[ProjectFile]: ProjectFile object if found, None otherwise
        """
        return self.db.query(ProjectFile).filter(
            and_(
                ProjectFile.project_id == project_id,
                ProjectFile.file_id == file_id,
                ProjectFile.deleted_at.is_(None)
            )
        ).first()

    def get_project_files_by_project_id(self, project_id: int) -> List[ProjectFile]:
        """
        Get all project files for a project (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            
        Returns:
            List[ProjectFile]: List of project file relationships
        """
        return self.db.query(ProjectFile).filter(
            and_(
                ProjectFile.project_id == project_id,
                ProjectFile.deleted_at.is_(None)
            )
        ).all()

    def get_project_files_by_file_id(self, file_id: int) -> List[ProjectFile]:
        """
        Get all project files for a file (excluding soft deleted).
        
        Args:
            file_id: ID of the file
            
        Returns:
            List[ProjectFile]: List of project file relationships
        """
        return self.db.query(ProjectFile).filter(
            and_(
                ProjectFile.file_id == file_id,
                ProjectFile.deleted_at.is_(None)
            )
        ).all()

    def get_project_files_by_project_id_paginated(self, project_id: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        Get all project files for a project with pagination (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            page: Page number for pagination
            per_page: Number of items per page
            
        Returns:
            Dict containing project files with pagination info
        """
        offset = (page - 1) * per_page
        
        query = self.db.query(ProjectFile).filter(
            and_(
                ProjectFile.project_id == project_id,
                ProjectFile.deleted_at.is_(None)
            )
        ).order_by(desc(ProjectFile.created_at))
        
        total = query.count()
        project_files = query.offset(offset).limit(per_page).all()
        
        total_pages = (total + per_page - 1) // per_page
        
        return {
            "project_files": project_files,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    def soft_delete_project_file(self, project_id: int, file_id: int) -> bool:
        """
        Soft delete a project file relationship by setting deleted_at timestamp.
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        project_file = self.get_project_file(project_id, file_id)
        if project_file:
            project_file.deleted_at = datetime.utcnow()
            return True
        return False

