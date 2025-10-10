from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from app.models.ai_model_query_category import AiModelQueryCategory


class AiModelQueryCategoryRepository:
    """
    Repository class for AiModelQueryCategory model.
    Handles all database operations related to AI model and query category relationships.
    """

    def __init__(self, db: Session):
        """
        Initialize AiModelQueryCategoryRepository with a database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_ai_model_query_category(self, ai_model_query_category: AiModelQueryCategory) -> AiModelQueryCategory:
        """
        Create a new AI model query category relationship in the database.
        
        Args:
            ai_model_query_category: AiModelQueryCategory instance to create
            
        Returns:
            AiModelQueryCategory: Created relationship instance
        """
        self.db.add(ai_model_query_category)
        self.db.commit()
        self.db.refresh(ai_model_query_category)
        return ai_model_query_category

    def get_ai_model_query_category_by_id(self, relationship_id: int) -> Optional[AiModelQueryCategory]:
        """
        Get an AI model query category relationship by its ID.
        
        Args:
            relationship_id: ID of the relationship
            
        Returns:
            Optional[AiModelQueryCategory]: Relationship instance if found, None otherwise
        """
        return self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.id == relationship_id).first()

    def get_ai_model_query_category_by_uuid(self, uuid: str) -> Optional[AiModelQueryCategory]:
        """
        Get an AI model query category relationship by its UUID.
        
        Args:
            uuid: UUID of the relationship
            
        Returns:
            Optional[AiModelQueryCategory]: Relationship instance if found, None otherwise
        """
        return self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.uuid == uuid).first()

    def get_relationships_by_ai_model_id(self, ai_model_id: int) -> List[AiModelQueryCategory]:
        """
        Get all relationships for a specific AI model.
        
        Args:
            ai_model_id: ID of the AI model
            
        Returns:
            List[AiModelQueryCategory]: List of relationship instances
        """
        return self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.ai_model_id == ai_model_id).all()

    def get_relationships_by_query_category_id(self, query_category_id: int) -> List[AiModelQueryCategory]:
        """
        Get all relationships for a specific query category.
        
        Args:
            query_category_id: ID of the query category
            
        Returns:
            List[AiModelQueryCategory]: List of relationship instances
        """
        return self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.query_category_id == query_category_id).all()

    def get_all_ai_model_query_categories(self) -> List[AiModelQueryCategory]:
        """
        Get all AI model query category relationships.
        
        Returns:
            List[AiModelQueryCategory]: List of all relationship instances
        """
        return self.db.query(AiModelQueryCategory).all()

    def get_relationship_by_ai_model_and_category(self, ai_model_id: int, query_category_id: int) -> Optional[AiModelQueryCategory]:
        """
        Get a specific relationship between an AI model and query category.
        
        Args:
            ai_model_id: ID of the AI model
            query_category_id: ID of the query category
            
        Returns:
            Optional[AiModelQueryCategory]: Relationship instance if found, None otherwise
        """
        return self.db.query(AiModelQueryCategory).filter(
            and_(
                AiModelQueryCategory.ai_model_id == ai_model_id,
                AiModelQueryCategory.query_category_id == query_category_id
            )
        ).first()

    def get_relationship_by_model_category_provider(self, ai_model_id: int, query_category_id: int, ai_service_provider_id: int) -> Optional[AiModelQueryCategory]:
        """
        Get a specific relationship between an AI model, query category, and service provider.
        
        Args:
            ai_model_id: ID of the AI model
            query_category_id: ID of the query category
            ai_service_provider_id: ID of the AI service provider
            
        Returns:
            Optional[AiModelQueryCategory]: Relationship instance if found, None otherwise
        """
        return self.db.query(AiModelQueryCategory).filter(
            and_(
                AiModelQueryCategory.ai_model_id == ai_model_id,
                AiModelQueryCategory.query_category_id == query_category_id,
                AiModelQueryCategory.ai_service_provider_id == ai_service_provider_id
            )
        ).first()

    def get_relationships_by_ai_service_provider_id(self, ai_service_provider_id: int) -> List[AiModelQueryCategory]:
        """
        Get all relationships for a specific AI service provider.
        
        Args:
            ai_service_provider_id: ID of the AI service provider
            
        Returns:
            List[AiModelQueryCategory]: List of relationship instances
        """
        return self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.ai_service_provider_id == ai_service_provider_id).all()

    def delete_relationships_by_ai_service_provider_id(self, ai_service_provider_id: int) -> bool:
        """
        Delete all relationships for a specific AI service provider.
        
        Args:
            ai_service_provider_id: ID of the AI service provider
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.ai_service_provider_id == ai_service_provider_id).delete()
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def update_ai_model_query_category(self, ai_model_query_category: AiModelQueryCategory) -> AiModelQueryCategory:
        """
        Update an existing AI model query category relationship in the database.
        
        Args:
            ai_model_query_category: AiModelQueryCategory instance to update
            
        Returns:
            AiModelQueryCategory: Updated relationship instance
        """
        self.db.commit()
        self.db.refresh(ai_model_query_category)
        return ai_model_query_category

    def delete_ai_model_query_category(self, ai_model_query_category: AiModelQueryCategory) -> bool:
        """
        Delete an AI model query category relationship from the database.
        
        Args:
            ai_model_query_category: AiModelQueryCategory instance to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            self.db.delete(ai_model_query_category)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def delete_relationships_by_ai_model_id(self, ai_model_id: int) -> bool:
        """
        Delete all relationships for a specific AI model.
        
        Args:
            ai_model_id: ID of the AI model
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.ai_model_id == ai_model_id).delete()
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def delete_relationships_by_query_category_id(self, query_category_id: int) -> bool:
        """
        Delete all relationships for a specific query category.
        
        Args:
            query_category_id: ID of the query category
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            self.db.query(AiModelQueryCategory).filter(AiModelQueryCategory.query_category_id == query_category_id).delete()
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False
