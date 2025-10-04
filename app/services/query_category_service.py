from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.models.query_category import QueryCategory
from app.repositories.query_category_repository import QueryCategoryRepository
from app.schemas.query_category import QueryCategoryCreate, QueryCategoryUpdate
from app.constants.error_types import (
    ERROR_QUERY_CATEGORY_NOT_FOUND,
    ERROR_QUERY_CATEGORY_ALREADY_EXISTS,
    ERROR_QUERY_CATEGORY_CREATION_FAILED,
    ERROR_QUERY_CATEGORY_UPDATE_FAILED,
    ERROR_QUERY_CATEGORY_DELETION_FAILED
)
from app.utils.response_handler import create_error_response


class QueryCategoryService:
    """
    Service class for QueryCategory business logic.
    Handles all business operations related to query categories.
    """

    def __init__(self, db: Session):
        """
        Initialize QueryCategoryService with a database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.query_category_repo = QueryCategoryRepository(db)

    def create_query_category(self, query_category_data: QueryCategoryCreate) -> Dict[str, Any]:
        """
        Create a new query category.
        
        Args:
            query_category_data: QueryCategory creation data
            
        Returns:
            Dict containing success status and created query category or error information
        """
        try:
            # Check if query category already exists
            existing_category = self.query_category_repo.get_query_category_by_name(query_category_data.name)
            if existing_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_ALREADY_EXISTS,
                    f"Query category with name '{query_category_data.name}' already exists"
                )

            # Create new query category
            query_category = QueryCategory(name=query_category_data.name)
            created_category = self.query_category_repo.create_query_category(query_category)
            
            return {
                "success": True,
                "data": created_category
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_CREATION_FAILED,
                f"Failed to create query category: {str(e)}"
            )

    def get_query_category_by_id(self, query_category_id: int) -> Dict[str, Any]:
        """
        Get a query category by its ID.
        
        Args:
            query_category_id: ID of the query category
            
        Returns:
            Dict containing success status and query category or error information
        """
        try:
            query_category = self.query_category_repo.get_query_category_by_id(query_category_id)
            if not query_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_NOT_FOUND,
                    f"Query category with ID {query_category_id} not found"
                )
            
            return {
                "success": True,
                "data": query_category
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve query category: {str(e)}"
            )

    def get_query_category_by_uuid(self, uuid: str) -> Dict[str, Any]:
        """
        Get a query category by its UUID.
        
        Args:
            uuid: UUID of the query category
            
        Returns:
            Dict containing success status and query category or error information
        """
        try:
            query_category = self.query_category_repo.get_query_category_by_uuid(uuid)
            if not query_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_NOT_FOUND,
                    f"Query category with UUID {uuid} not found"
                )
            
            return {
                "success": True,
                "data": query_category
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve query category: {str(e)}"
            )

    def get_query_category_by_name(self, name: str) -> Dict[str, Any]:
        """
        Get a query category by its name.
        
        Args:
            name: Name of the query category
            
        Returns:
            Dict containing success status and query category or error information
        """
        try:
            query_category = self.query_category_repo.get_query_category_by_name(name)
            if not query_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_NOT_FOUND,
                    f"Query category with name '{name}' not found"
                )
            
            return {
                "success": True,
                "data": query_category
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve query category: {str(e)}"
            )

    def get_all_query_categories(self) -> Dict[str, Any]:
        """
        Get all query categories.
        
        Returns:
            Dict containing success status and list of query categories or error information
        """
        try:
            query_categories = self.query_category_repo.get_all_query_categories()
            
            return {
                "success": True,
                "data": query_categories
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve query categories: {str(e)}"
            )

    def update_query_category(self, query_category_id: int, query_category_data: QueryCategoryUpdate) -> Dict[str, Any]:
        """
        Update an existing query category.
        
        Args:
            query_category_id: ID of the query category to update
            query_category_data: Updated query category data
            
        Returns:
            Dict containing success status and updated query category or error information
        """
        try:
            query_category = self.query_category_repo.get_query_category_by_id(query_category_id)
            if not query_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_NOT_FOUND,
                    f"Query category with ID {query_category_id} not found"
                )

            # Check if name is being updated and if it already exists
            if query_category_data.name and query_category_data.name != query_category.name:
                existing_category = self.query_category_repo.get_query_category_by_name(query_category_data.name)
                if existing_category:
                    return create_error_response(
                        ERROR_QUERY_CATEGORY_ALREADY_EXISTS,
                        f"Query category with name '{query_category_data.name}' already exists"
                    )
                query_category.name = query_category_data.name

            updated_category = self.query_category_repo.update_query_category(query_category)
            
            return {
                "success": True,
                "data": updated_category
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_UPDATE_FAILED,
                f"Failed to update query category: {str(e)}"
            )

    def delete_query_category(self, query_category_id: int) -> Dict[str, Any]:
        """
        Delete a query category.
        
        Args:
            query_category_id: ID of the query category to delete
            
        Returns:
            Dict containing success status or error information
        """
        try:
            query_category = self.query_category_repo.get_query_category_by_id(query_category_id)
            if not query_category:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_NOT_FOUND,
                    f"Query category with ID {query_category_id} not found"
                )

            success = self.query_category_repo.delete_query_category(query_category)
            if not success:
                return create_error_response(
                    ERROR_QUERY_CATEGORY_DELETION_FAILED,
                    "Failed to delete query category"
                )
            
            return {
                "success": True,
                "message": "Query category deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_CATEGORY_DELETION_FAILED,
                f"Failed to delete query category: {str(e)}"
            )