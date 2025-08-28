from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.query_usage import QueryUsage
from app.schemas.query_usage import QueryUsageCreate, QueryUsageUpdate
from typing import Optional, List, Dict, Any
from app.services.uuid_service import uuid_service

class QueryUsageRepository:
    """
    Repository class for query usage-related database operations.
    
    This repository handles all database interactions for query usage management,
    including CRUD operations and user-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize QueryUsageRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_query_usage(self, usage_data: QueryUsageCreate) -> QueryUsage:
        """
        Create a new query usage record.
        
        Args:
            usage_data: Query usage creation data
            
        Returns:
            QueryUsage: Created query usage instance
        """
        query_usage = QueryUsage(**usage_data.dict())
        self.db.add(query_usage)
        self.db.commit()
        self.db.refresh(query_usage)
        return query_usage

    def get_query_usage_by_uuid(self, encoded_uuid: str) -> Optional[QueryUsage]:
        """
        Get query usage by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[QueryUsage]: Query usage instance if found, None otherwise
        """
        try:
            original_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(QueryUsage).filter(QueryUsage.uuid == original_uuid).first()
        except ValueError:
            return None

    def get_query_usage_by_id(self, usage_id: int) -> Optional[QueryUsage]:
        """
        Get query usage by ID.
        
        Args:
            usage_id: Query usage ID
            
        Returns:
            Optional[QueryUsage]: Query usage instance if found, None otherwise
        """
        return self.db.query(QueryUsage).filter(QueryUsage.id == usage_id).first()

    def get_query_usages_by_user_id(self, user_uuid: str, skip: int = 0, limit: int = 100) -> List[QueryUsage]:
        """
        Get query usages for a specific user with pagination.
        
        Args:
            user_uuid: User UUID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[QueryUsage]: List of query usage instances
        """
        return self.db.query(QueryUsage)\
            .filter(QueryUsage.user_id == user_uuid)\
            .order_by(desc(QueryUsage.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    def get_query_usages_by_user_encoded_uuid(self, encoded_user_uuid: str, skip: int = 0, limit: int = 100) -> List[QueryUsage]:
        """
        Get query usages for a specific user by encoded UUID with pagination.
        
        Args:
            encoded_user_uuid: Encoded user UUID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[QueryUsage]: List of query usage instances
        """
        try:
            original_user_uuid = uuid_service.decode_uuid(encoded_user_uuid)
            return self.get_query_usages_by_user_id(original_user_uuid, skip, limit)
        except ValueError:
            return []

    def update_query_usage(self, usage_id: int, update_data: QueryUsageUpdate) -> Optional[QueryUsage]:
        """
        Update an existing query usage record.
        
        Args:
            usage_id: Query usage ID
            update_data: Update data
            
        Returns:
            Optional[QueryUsage]: Updated query usage instance if found, None otherwise
        """
        query_usage = self.get_query_usage_by_id(usage_id)
        if not query_usage:
            return None
        
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(query_usage, field, value)
        
        self.db.commit()
        self.db.refresh(query_usage)
        return query_usage

    def delete_query_usage(self, usage_id: int) -> bool:
        """
        Delete a query usage record.
        
        Args:
            usage_id: Query usage ID
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        query_usage = self.get_query_usage_by_id(usage_id)
        if not query_usage:
            return False
        
        self.db.delete(query_usage)
        self.db.commit()
        return True

    def get_total_query_usages_by_user(self, user_uuid: str) -> int:
        """
        Get total count of query usages for a specific user.
        
        Args:
            user_uuid: User UUID
            
        Returns:
            int: Total count of query usages
        """
        return self.db.query(QueryUsage).filter(QueryUsage.user_id == user_uuid).count()

    def get_total_query_usages_by_user_encoded_uuid(self, encoded_user_uuid: str) -> int:
        """
        Get total count of query usages for a specific user by encoded UUID.
        
        Args:
            encoded_user_uuid: Encoded user UUID
            
        Returns:
            int: Total count of query usages
        """
        try:
            original_user_uuid = uuid_service.decode_uuid(encoded_user_uuid)
            return self.get_total_query_usages_by_user(original_user_uuid)
        except ValueError:
            return 0

    def get_query_usage_by_message_ids(self, input_message_id: str = None, output_message_id: str = None) -> Optional[QueryUsage]:
        """
        Get query usage by message IDs.
        
        Args:
            input_message_id: Input message UUID
            output_message_id: Output message UUID
            
        Returns:
            Optional[QueryUsage]: Query usage instance if found, None otherwise
        """
        query = self.db.query(QueryUsage)
        
        if input_message_id:
            query = query.filter(QueryUsage.input_message_id == input_message_id)
        
        if output_message_id:
            query = query.filter(QueryUsage.output_message_id == output_message_id)
        
        return query.first()

    def get_query_usages_by_status(self, status: int, skip: int = 0, limit: int = 100) -> List[QueryUsage]:
        """
        Get query usages by status with pagination.
        
        Args:
            status: Query usage status
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[QueryUsage]: List of query usage instances
        """
        return self.db.query(QueryUsage)\
            .filter(QueryUsage.status == status)\
            .order_by(desc(QueryUsage.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    def get_all_query_usages(self, skip: int = 0, limit: int = 100) -> List[QueryUsage]:
        """
        Get all query usages with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[QueryUsage]: List of query usage instances
        """
        return self.db.query(QueryUsage)\
            .order_by(desc(QueryUsage.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    def get_total_query_usages(self) -> int:
        """
        Get total count of all query usages.
        
        Returns:
            int: Total count of query usages
        """
        return self.db.query(QueryUsage).count()
