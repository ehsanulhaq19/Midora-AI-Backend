from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from app.models.query_category import QueryCategory


class QueryCategoryRepository:
    """
    Repository class for QueryCategory model.
    Handles all database operations related to query categories.
    """

    def __init__(self, db: Session):
        """
        Initialize QueryCategoryRepository with a database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_query_category(self, query_category: QueryCategory) -> QueryCategory:
        """
        Create a new query category in the database.
        
        Args:
            query_category: QueryCategory instance to create
            
        Returns:
            QueryCategory: Created query category instance
        """
        self.db.add(query_category)
        self.db.commit()
        self.db.refresh(query_category)
        return query_category

    def get_query_category_by_id(self, query_category_id: int) -> Optional[QueryCategory]:
        """
        Get a query category by its ID.
        
        Args:
            query_category_id: ID of the query category
            
        Returns:
            Optional[QueryCategory]: Query category instance if found, None otherwise
        """
        return self.db.query(QueryCategory).filter(QueryCategory.id == query_category_id).first()

    def get_query_category_by_uuid(self, uuid: str) -> Optional[QueryCategory]:
        """
        Get a query category by its UUID.
        
        Args:
            uuid: UUID of the query category
            
        Returns:
            Optional[QueryCategory]: Query category instance if found, None otherwise
        """
        return self.db.query(QueryCategory).filter(QueryCategory.uuid == uuid).first()

    def get_query_category_by_name(self, name: str) -> Optional[QueryCategory]:
        """
        Get a query category by its name.
        
        Args:
            name: Name of the query category
            
        Returns:
            Optional[QueryCategory]: Query category instance if found, None otherwise
        """
        return self.db.query(QueryCategory).filter(QueryCategory.name == name).first()

    def get_all_query_categories(self) -> List[QueryCategory]:
        """
        Get all query categories.
        
        Returns:
            List[QueryCategory]: List of all query category instances
        """
        return self.db.query(QueryCategory).all()

    def update_query_category(self, query_category: QueryCategory) -> QueryCategory:
        """
        Update an existing query category in the database.
        
        Args:
            query_category: QueryCategory instance to update
            
        Returns:
            QueryCategory: Updated query category instance
        """
        self.db.commit()
        self.db.refresh(query_category)
        return query_category

    def delete_query_category(self, query_category: QueryCategory) -> bool:
        """
        Delete a query category from the database.
        
        Args:
            query_category: QueryCategory instance to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            self.db.delete(query_category)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False
