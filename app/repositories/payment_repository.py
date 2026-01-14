from sqlalchemy.orm import Session
from app.models.payment import Payment
from app.schemas.payment import PaymentCreate, PaymentUpdate
from typing import Optional, List


class PaymentRepository:
    """
    Repository class for payment-related database operations.
    
    This repository handles all database interactions for payment management,
    including CRUD operations and payment-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PaymentRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_payment_by_id(self, payment_id: int) -> Optional[Payment]:
        """
        Get payment by internal ID.
        
        Args:
            payment_id: Payment's internal ID
            
        Returns:
            Optional[Payment]: Payment object if found, None otherwise
        """
        return self.db.query(Payment).filter(Payment.id == payment_id).first()

    def get_payment_by_uuid(self, uuid: str) -> Optional[Payment]:
        """
        Get payment by UUID.
        
        Args:
            uuid: Payment's UUID
            
        Returns:
            Optional[Payment]: Payment object if found, None otherwise
        """
        return self.db.query(Payment).filter(Payment.uuid == uuid).first()

    def get_payments_by_user_id(self, user_id: int) -> List[Payment]:
        """
        Get all payments for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[Payment]: List of payment objects for the user
        """
        return self.db.query(Payment).filter(Payment.user_id == user_id).all()

    def get_payments_by_subscription_id(self, subscription_id: int) -> List[Payment]:
        """
        Get all payments for a specific subscription.
        
        Args:
            subscription_id: Subscription's internal ID
            
        Returns:
            List[Payment]: List of payment objects for the subscription ordered by created_at desc
        """
        return self.db.query(Payment).filter(
            Payment.subscription_id == subscription_id
        ).order_by(Payment.created_at.desc()).all()

    def create_payment(self, payment_data: PaymentCreate) -> Payment:
        """
        Create a new payment.
        
        Args:
            payment_data: Payment creation data
            
        Returns:
            Payment: Created payment object
        """
        db_payment = Payment(
            user_id=payment_data.user_id,
            subscription_id=payment_data.subscription_id,
            amount=payment_data.amount,
            currency=payment_data.currency,
            status=payment_data.status,
            payment_method=payment_data.payment_method,
            payment_provider_invoice_id=payment_data.payment_provider_invoice_id,
            discount_applied=payment_data.discount_applied,
            provider_type=payment_data.provider_type,
            provider_subscription_id=payment_data.provider_subscription_id,
            provider_status=payment_data.provider_status,
            response_payload=payment_data.response_payload,
            user_payment_method_id=payment_data.user_payment_method_id
        )
        self.db.add(db_payment)
        self.db.commit()
        self.db.refresh(db_payment)
        return db_payment

    def update_payment(self, payment_id: int, update_data: PaymentUpdate) -> Optional[Payment]:
        """
        Update payment with provided data.
        
        Args:
            payment_id: Payment's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[Payment]: Updated payment object if successful, None otherwise
        """
        payment = self.get_payment_by_id(payment_id)
        if payment:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(payment, field):
                    setattr(payment, field, value)
            self.db.commit()
            self.db.refresh(payment)
            return payment
        return None

    def delete_payment(self, payment_id: int) -> bool:
        """
        Delete payment by ID.
        
        Args:
            payment_id: Payment's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        payment = self.get_payment_by_id(payment_id)
        if payment:
            self.db.delete(payment)
            self.db.commit()
            return True
        return False

    def get_payments_with_filters(
        self,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        payment_method: Optional[str] = None,
        start_date: Optional[object] = None,
        end_date: Optional[object] = None,
        user_id: Optional[int] = None
    ):
        """
        Get paginated payments with optional filters.
        
        Args:
            skip: Number of records to skip for pagination
            limit: Number of records to return
            status: Filter by payment status
            payment_method: Filter by payment method
            start_date: Filter by created_at start date
            end_date: Filter by created_at end date
            user_id: Filter by user ID
            
        Returns:
            tuple: (list of payments, total count)
        """
        query = self.db.query(Payment)
        
        if user_id:
            query = query.filter(Payment.user_id == user_id)
        
        if status:
            query = query.filter(Payment.status == status)
        
        if payment_method:
            query = query.filter(Payment.payment_method == payment_method)
        
        if start_date:
            query = query.filter(Payment.created_at >= start_date)
        
        if end_date:
            query = query.filter(Payment.created_at <= end_date)
        
        total_count = query.count()
        
        payments = query.order_by(Payment.created_at.desc()).offset(skip).limit(limit).all()
        
        return payments, total_count

