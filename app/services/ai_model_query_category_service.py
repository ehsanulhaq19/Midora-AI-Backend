from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.models.ai_model_query_category import AiModelQueryCategory
from app.repositories.ai_model_query_category_repository import AiModelQueryCategoryRepository
from app.schemas.ai_model_query_category import AiModelQueryCategoryCreate, AiModelQueryCategoryUpdate
from app.constants.error_types import (
    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
    ERROR_AI_MODEL_QUERY_CATEGORY_ALREADY_EXISTS,
    ERROR_AI_MODEL_QUERY_CATEGORY_CREATION_FAILED,
    ERROR_AI_MODEL_QUERY_CATEGORY_UPDATE_FAILED,
    ERROR_AI_MODEL_QUERY_CATEGORY_DELETION_FAILED
)
from app.utils.response_handler import create_error_response


class AiModelQueryCategoryService:
    """
    Service class for AiModelQueryCategory business logic.
    Handles all business operations related to AI model and query category relationships.
    """

    def __init__(self, db: Session):
        """
        Initialize AiModelQueryCategoryService with a database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.ai_model_query_category_repo = AiModelQueryCategoryRepository(db)

    def create_ai_model_query_category(self, relationship_data: AiModelQueryCategoryCreate) -> Dict[str, Any]:
        """
        Create a new AI model query category relationship.
        
        Args:
            relationship_data: AiModelQueryCategory creation data
            
        Returns:
            Dict containing success status and created relationship or error information
        """
        try:
            # Check if relationship already exists with service provider
            existing_relationship = self.ai_model_query_category_repo.get_relationship_by_model_category_provider(
                relationship_data.ai_model_id, 
                relationship_data.query_category_id,
                relationship_data.ai_service_provider_id
            )
            if existing_relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_ALREADY_EXISTS,
                    f"Relationship between AI model ID {relationship_data.ai_model_id}, query category ID {relationship_data.query_category_id}, and service provider ID {relationship_data.ai_service_provider_id} already exists"
                )

            # Create new relationship
            relationship = AiModelQueryCategory(
                ai_model_id=relationship_data.ai_model_id,
                query_category_id=relationship_data.query_category_id,
                ai_service_provider_id=relationship_data.ai_service_provider_id,
                ai_provider_max_rank=relationship_data.ai_provider_max_rank,
                ai_provider_min_rank=relationship_data.ai_provider_min_rank,
                ai_model_max_rank=relationship_data.ai_model_max_rank,
                ai_model_min_rank=relationship_data.ai_model_min_rank
            )
            created_relationship = self.ai_model_query_category_repo.create_ai_model_query_category(relationship)
            
            return {
                "success": True,
                "data": created_relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_CREATION_FAILED,
                f"Failed to create AI model query category relationship: {str(e)}"
            )

    def get_ai_model_query_category_by_id(self, relationship_id: int) -> Dict[str, Any]:
        """
        Get an AI model query category relationship by its ID.
        
        Args:
            relationship_id: ID of the relationship
            
        Returns:
            Dict containing success status and relationship or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_ai_model_query_category_by_id(relationship_id)
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"AI model query category relationship with ID {relationship_id} not found"
                )
            
            return {
                "success": True,
                "data": relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve AI model query category relationship: {str(e)}"
            )

    def get_ai_model_query_category_by_uuid(self, uuid: str) -> Dict[str, Any]:
        """
        Get an AI model query category relationship by its UUID.
        
        Args:
            uuid: UUID of the relationship
            
        Returns:
            Dict containing success status and relationship or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_ai_model_query_category_by_uuid(uuid)
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"AI model query category relationship with UUID {uuid} not found"
                )
            
            return {
                "success": True,
                "data": relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve AI model query category relationship: {str(e)}"
            )

    def get_relationships_by_ai_model_id(self, ai_model_id: int) -> Dict[str, Any]:
        """
        Get all relationships for a specific AI model.
        
        Args:
            ai_model_id: ID of the AI model
            
        Returns:
            Dict containing success status and list of relationships or error information
        """
        try:
            relationships = self.ai_model_query_category_repo.get_relationships_by_ai_model_id(ai_model_id)
            
            return {
                "success": True,
                "data": relationships
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve relationships for AI model: {str(e)}"
            )

    def get_relationships_by_query_category_id(self, query_category_id: int) -> Dict[str, Any]:
        """
        Get all relationships for a specific query category.
        
        Args:
            query_category_id: ID of the query category
            
        Returns:
            Dict containing success status and list of relationships or error information
        """
        try:
            relationships = self.ai_model_query_category_repo.get_relationships_by_query_category_id(query_category_id)
            
            return {
                "success": True,
                "data": relationships
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve relationships for query category: {str(e)}"
            )

    def get_all_ai_model_query_categories(self) -> Dict[str, Any]:
        """
        Get all AI model query category relationships.
        
        Returns:
            Dict containing success status and list of relationships or error information
        """
        try:
            relationships = self.ai_model_query_category_repo.get_all_ai_model_query_categories()
            
            return {
                "success": True,
                "data": relationships
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve AI model query category relationships: {str(e)}"
            )

    def get_relationship_by_model_and_category(self, ai_model_id: int, query_category_id: int) -> Dict[str, Any]:
        """
        Get a specific relationship between an AI model and query category.
        
        Args:
            ai_model_id: ID of the AI model
            query_category_id: ID of the query category
            
        Returns:
            Dict containing success status and relationship or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_relationship_by_ai_model_and_category(
                ai_model_id, query_category_id
            )
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"Relationship between AI model ID {ai_model_id} and query category ID {query_category_id} not found"
                )
            
            return {
                "success": True,
                "data": relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve AI model query category relationship: {str(e)}"
            )

    def get_relationship_by_model_category_provider(self, ai_model_id: int, query_category_id: int, ai_service_provider_id: int) -> Dict[str, Any]:
        """
        Get a specific relationship between an AI model, query category, and service provider.
        
        Args:
            ai_model_id: ID of the AI model
            query_category_id: ID of the query category
            ai_service_provider_id: ID of the AI service provider
            
        Returns:
            Dict containing success status and relationship or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_relationship_by_model_category_provider(
                ai_model_id, query_category_id, ai_service_provider_id
            )
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"Relationship between AI model ID {ai_model_id}, query category ID {query_category_id}, and service provider ID {ai_service_provider_id} not found"
                )
            
            return {
                "success": True,
                "data": relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve AI model query category relationship: {str(e)}"
            )

    def get_relationships_by_ai_service_provider_id(self, ai_service_provider_id: int) -> Dict[str, Any]:
        """
        Get all relationships for a specific AI service provider.
        
        Args:
            ai_service_provider_id: ID of the AI service provider
            
        Returns:
            Dict containing success status and list of relationships or error information
        """
        try:
            relationships = self.ai_model_query_category_repo.get_relationships_by_ai_service_provider_id(ai_service_provider_id)
            
            return {
                "success": True,
                "data": relationships
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                f"Failed to retrieve relationships for AI service provider: {str(e)}"
            )

    def update_ai_model_query_category(self, relationship_id: int, relationship_data: AiModelQueryCategoryUpdate) -> Dict[str, Any]:
        """
        Update an existing AI model query category relationship.
        
        Args:
            relationship_id: ID of the relationship to update
            relationship_data: Updated relationship data
            
        Returns:
            Dict containing success status and updated relationship or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_ai_model_query_category_by_id(relationship_id)
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"AI model query category relationship with ID {relationship_id} not found"
                )

            # Update fields if provided
            if relationship_data.ai_model_id is not None:
                relationship.ai_model_id = relationship_data.ai_model_id
            if relationship_data.query_category_id is not None:
                relationship.query_category_id = relationship_data.query_category_id
            if relationship_data.ai_service_provider_id is not None:
                relationship.ai_service_provider_id = relationship_data.ai_service_provider_id
            if relationship_data.ai_provider_max_rank is not None:
                relationship.ai_provider_max_rank = relationship_data.ai_provider_max_rank
            if relationship_data.ai_provider_min_rank is not None:
                relationship.ai_provider_min_rank = relationship_data.ai_provider_min_rank
            if relationship_data.ai_model_max_rank is not None:
                relationship.ai_model_max_rank = relationship_data.ai_model_max_rank
            if relationship_data.ai_model_min_rank is not None:
                relationship.ai_model_min_rank = relationship_data.ai_model_min_rank

            updated_relationship = self.ai_model_query_category_repo.update_ai_model_query_category(relationship)
            
            return {
                "success": True,
                "data": updated_relationship
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_UPDATE_FAILED,
                f"Failed to update AI model query category relationship: {str(e)}"
            )

    def delete_ai_model_query_category(self, relationship_id: int) -> Dict[str, Any]:
        """
        Delete an AI model query category relationship.
        
        Args:
            relationship_id: ID of the relationship to delete
            
        Returns:
            Dict containing success status or error information
        """
        try:
            relationship = self.ai_model_query_category_repo.get_ai_model_query_category_by_id(relationship_id)
            if not relationship:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_NOT_FOUND,
                    f"AI model query category relationship with ID {relationship_id} not found"
                )

            success = self.ai_model_query_category_repo.delete_ai_model_query_category(relationship)
            if not success:
                return create_error_response(
                    ERROR_AI_MODEL_QUERY_CATEGORY_DELETION_FAILED,
                    "Failed to delete AI model query category relationship"
                )
            
            return {
                "success": True,
                "message": "AI model query category relationship deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_QUERY_CATEGORY_DELETION_FAILED,
                f"Failed to delete AI model query category relationship: {str(e)}"
            )
