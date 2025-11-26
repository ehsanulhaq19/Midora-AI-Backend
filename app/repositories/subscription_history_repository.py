from sqlalchemy.orm import Session
from app.models.subscription_history import SubscriptionHistory
from app.schemas.subscription_history import SubscriptionHistoryCreate, SubscriptionHistoryUpdate
from typing import Optional, List


class SubscriptionHistoryRepository:
    """
    Repository class for subscription history-related database operations.
    
    This repository handles all database interactions for subscription history management,
    including CRUD operations and history-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionHistoryRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_history_by_id(self, history_id: int) -> Optional[SubscriptionHistory]:
        """
        Get subscription history by internal ID.
        
        Args:
            history_id: History's internal ID
            
        Returns:
            Optional[SubscriptionHistory]: History object if found, None otherwise
        """
        return self.db.query(SubscriptionHistory).filter(SubscriptionHistory.id == history_id).first()

    def get_history_by_uuid(self, uuid: str) -> Optional[SubscriptionHistory]:
        """
        Get subscription history by UUID.
        
        Args:
            uuid: History's UUID
            
        Returns:
            Optional[SubscriptionHistory]: History object if found, None otherwise
        """
        return self.db.query(SubscriptionHistory).filter(SubscriptionHistory.uuid == uuid).first()

    def get_history_by_user_id(self, user_id: int) -> List[SubscriptionHistory]:
        """
        Get all subscription history for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[SubscriptionHistory]: List of history objects for the user
        """
        return self.db.query(SubscriptionHistory).filter(SubscriptionHistory.user_id == user_id).all()

    def get_history_by_subscription_id(self, subscription_id: int) -> List[SubscriptionHistory]:
        """
        Get all subscription history for a specific subscription.
        
        Args:
            subscription_id: Subscription's internal ID
            
        Returns:
            List[SubscriptionHistory]: List of history objects for the subscription
        """
        return self.db.query(SubscriptionHistory).filter(SubscriptionHistory.subscription_id == subscription_id).all()

    def create_history(self, history_data: SubscriptionHistoryCreate) -> SubscriptionHistory:
        """
        Create a new subscription history entry.
        
        Args:
            history_data: History creation data
            
        Returns:
            SubscriptionHistory: Created history object
        """
        db_history = SubscriptionHistory(
            user_id=history_data.user_id,
            subscription_id=history_data.subscription_id,
            plan_id=history_data.plan_id,
            action=history_data.action,
            old_plan_id=history_data.old_plan_id,
            billing_cycle=history_data.billing_cycle,
            amount_paid=history_data.amount_paid
        )
        self.db.add(db_history)
        self.db.commit()
        self.db.refresh(db_history)
        return db_history

    def update_history(self, history_id: int, update_data: SubscriptionHistoryUpdate) -> Optional[SubscriptionHistory]:
        """
        Update subscription history with provided data.
        
        Args:
            history_id: History's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[SubscriptionHistory]: Updated history object if successful, None otherwise
        """
        history = self.get_history_by_id(history_id)
        if history:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(history, field):
                    setattr(history, field, value)
            self.db.commit()
            self.db.refresh(history)
            return history
        return None

    def delete_history(self, history_id: int) -> bool:
        """
        Delete subscription history by ID.
        
        Args:
            history_id: History's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        history = self.get_history_by_id(history_id)
        if history:
            self.db.delete(history)
            self.db.commit()
            return True
        return False

