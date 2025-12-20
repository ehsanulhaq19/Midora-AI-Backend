from sqlalchemy.orm import Session
from app.models.invoice_subscription import InvoiceSubscription
from app.schemas.invoice import InvoiceSubscriptionCreate
from typing import Optional, List


class InvoiceSubscriptionRepository:
    """
    Repository class for invoice subscription-related database operations.
    
    This repository handles all database interactions for invoice subscription management,
    including CRUD operations and invoice subscription-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize InvoiceSubscriptionRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_invoice_subscription_by_id(self, invoice_subscription_id: int) -> Optional[InvoiceSubscription]:
        """
        Get invoice subscription by internal ID.
        
        Args:
            invoice_subscription_id: Invoice subscription's internal ID
            
        Returns:
            Optional[InvoiceSubscription]: Invoice subscription object if found, None otherwise
        """
        return self.db.query(InvoiceSubscription).filter(InvoiceSubscription.id == invoice_subscription_id).first()

    def get_invoice_subscription_by_uuid(self, uuid: str) -> Optional[InvoiceSubscription]:
        """
        Get invoice subscription by UUID.
        
        Args:
            uuid: Invoice subscription's UUID
            
        Returns:
            Optional[InvoiceSubscription]: Invoice subscription object if found, None otherwise
        """
        return self.db.query(InvoiceSubscription).filter(InvoiceSubscription.uuid == uuid).first()

    def get_invoice_subscriptions_by_user_id(self, user_id: int) -> List[InvoiceSubscription]:
        """
        Get all invoice subscriptions for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[InvoiceSubscription]: List of invoice subscription objects for the user
        """
        return self.db.query(InvoiceSubscription).filter(
            InvoiceSubscription.user_id == user_id
        ).order_by(InvoiceSubscription.created_at.desc()).all()

    def get_invoice_subscriptions_by_subscription_id(self, subscription_id: int) -> List[InvoiceSubscription]:
        """
        Get all invoice subscriptions for a specific subscription.
        
        Args:
            subscription_id: Subscription's internal ID
            
        Returns:
            List[InvoiceSubscription]: List of invoice subscription objects for the subscription
        """
        return self.db.query(InvoiceSubscription).filter(
            InvoiceSubscription.subscription_id == subscription_id
        ).order_by(InvoiceSubscription.created_at.desc()).all()

    def get_invoice_subscription_by_invoice_id(self, invoice_id: int) -> Optional[InvoiceSubscription]:
        """
        Get invoice subscription by invoice ID.
        
        Args:
            invoice_id: Invoice's internal ID
            
        Returns:
            Optional[InvoiceSubscription]: Invoice subscription object if found, None otherwise
        """
        return self.db.query(InvoiceSubscription).filter(
            InvoiceSubscription.invoice_id == invoice_id
        ).first()

    def create_invoice_subscription(self, invoice_subscription_data: InvoiceSubscriptionCreate) -> InvoiceSubscription:
        """
        Create a new invoice subscription.
        
        Args:
            invoice_subscription_data: Invoice subscription creation data
            
        Returns:
            InvoiceSubscription: Created invoice subscription object
        """
        db_invoice_subscription = InvoiceSubscription(
            invoice_id=invoice_subscription_data.invoice_id,
            subscription_id=invoice_subscription_data.subscription_id,
            user_id=invoice_subscription_data.user_id
        )
        self.db.add(db_invoice_subscription)
        self.db.commit()
        self.db.refresh(db_invoice_subscription)
        return db_invoice_subscription

    def delete_invoice_subscription(self, invoice_subscription_id: int) -> bool:
        """
        Delete invoice subscription by ID.
        
        Args:
            invoice_subscription_id: Invoice subscription's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        invoice_subscription = self.get_invoice_subscription_by_id(invoice_subscription_id)
        if invoice_subscription:
            self.db.delete(invoice_subscription)
            self.db.commit()
            return True
        return False

