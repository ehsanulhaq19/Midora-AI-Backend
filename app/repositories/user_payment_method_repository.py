from sqlalchemy.orm import Session
from app.models.user_payment_method import UserPaymentMethod
from app.schemas.user_payment_method import UserPaymentMethodCreate, UserPaymentMethodUpdate
from typing import Optional, List
from datetime import datetime


class UserPaymentMethodRepository:
    """
    Repository class for user payment method-related database operations.
    
    This repository handles all database interactions for user payment method management,
    including CRUD operations and payment method-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserPaymentMethodRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_user_payment_method_by_id(self, payment_method_id: int) -> Optional[UserPaymentMethod]:
        """
        Get user payment method by internal ID.
        
        Args:
            payment_method_id: User payment method's internal ID
            
        Returns:
            Optional[UserPaymentMethod]: User payment method object if found, None otherwise
        """
        return self.db.query(UserPaymentMethod).filter(UserPaymentMethod.id == payment_method_id).first()

    def get_user_payment_method_by_uuid(self, uuid: str) -> Optional[UserPaymentMethod]:
        """
        Get user payment method by UUID.
        
        Args:
            uuid: User payment method's UUID
            
        Returns:
            Optional[UserPaymentMethod]: User payment method object if found, None otherwise
        """
        return self.db.query(UserPaymentMethod).filter(UserPaymentMethod.uuid == uuid).first()

    def get_active_user_payment_methods_by_user_id(self, user_id: int) -> List[UserPaymentMethod]:
        """
        Get all active (not deleted) payment methods for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[UserPaymentMethod]: List of active user payment method objects for the user
        """
        return self.db.query(UserPaymentMethod).filter(
            UserPaymentMethod.user_id == user_id,
            UserPaymentMethod.deleted_at.is_(None)
        ).all()

    def get_user_payment_method_by_payment_method_id(
        self,
        user_id: int,
        payment_method_id: str,
        provider_type: str
    ) -> Optional[UserPaymentMethod]:
        """
        Get user payment method by payment gateway payment method ID.
        
        Args:
            user_id: User's internal ID
            payment_method_id: Payment gateway payment method ID
            provider_type: Payment provider type
            
        Returns:
            Optional[UserPaymentMethod]: User payment method object if found, None otherwise
        """
        return self.db.query(UserPaymentMethod).filter(
            UserPaymentMethod.user_id == user_id,
            UserPaymentMethod.payment_method_id == payment_method_id,
            UserPaymentMethod.provider_type == provider_type,
            UserPaymentMethod.deleted_at.is_(None)
        ).first()

    def create_user_payment_method(self, payment_method_data: UserPaymentMethodCreate) -> UserPaymentMethod:
        """
        Create a new user payment method.
        
        Args:
            payment_method_data: User payment method creation data
            
        Returns:
            UserPaymentMethod: Created user payment method object
        """
        db_payment_method = UserPaymentMethod(
            user_id=payment_method_data.user_id,
            type=payment_method_data.type,
            card_name=payment_method_data.card_name,
            last_4_digits=payment_method_data.last_4_digits,
            saved_card_info=payment_method_data.saved_card_info,
            payment_method_id=payment_method_data.payment_method_id,
            provider_type=payment_method_data.provider_type,
            customer_id=payment_method_data.customer_id
        )
        self.db.add(db_payment_method)
        self.db.commit()
        self.db.refresh(db_payment_method)
        return db_payment_method

    def update_user_payment_method(
        self,
        payment_method_id: int,
        update_data: UserPaymentMethodUpdate
    ) -> Optional[UserPaymentMethod]:
        """
        Update user payment method with provided data.
        
        Args:
            payment_method_id: User payment method's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[UserPaymentMethod]: Updated user payment method object if successful, None otherwise
        """
        payment_method = self.get_user_payment_method_by_id(payment_method_id)
        if payment_method:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(payment_method, field):
                    setattr(payment_method, field, value)
            self.db.commit()
            self.db.refresh(payment_method)
            return payment_method
        return None

    def soft_delete_user_payment_method(self, payment_method_id: int) -> bool:
        """
        Soft delete user payment method by ID.
        
        Args:
            payment_method_id: User payment method's internal ID
            
        Returns:
            bool: True if soft deletion successful, False otherwise
        """
        payment_method = self.get_user_payment_method_by_id(payment_method_id)
        if payment_method:
            payment_method.deleted_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(payment_method)
            return True
        return False

    def delete_user_payment_method(self, payment_method_id: int) -> bool:
        """
        Hard delete user payment method by ID.
        
        Args:
            payment_method_id: User payment method's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        payment_method = self.get_user_payment_method_by_id(payment_method_id)
        if payment_method:
            self.db.delete(payment_method)
            self.db.commit()
            return True
        return False

