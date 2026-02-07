from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from app.models.invoice_subscription_log import InvoiceSubscriptionLog
from app.schemas.invoice_subscription_log import InvoiceSubscriptionLogCreate
from typing import Optional, List, Tuple
from datetime import datetime


class InvoiceSubscriptionLogRepository:
    """
    Repository class for invoice subscription log-related database operations.
    
    This repository handles all database interactions for invoice subscription log management,
    including CRUD operations and invoice subscription log-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize InvoiceSubscriptionLogRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_invoice_subscription_log_by_id(self, invoice_subscription_log_id: int) -> Optional[InvoiceSubscriptionLog]:
        """
        Get invoice subscription log by internal ID.
        
        Args:
            invoice_subscription_log_id: Invoice subscription log's internal ID
            
        Returns:
            Optional[InvoiceSubscriptionLog]: Invoice subscription log object if found, None otherwise
        """
        return self.db.query(InvoiceSubscriptionLog).filter(InvoiceSubscriptionLog.id == invoice_subscription_log_id).first()

    def get_invoice_subscription_log_by_uuid(self, uuid: str) -> Optional[InvoiceSubscriptionLog]:
        """
        Get invoice subscription log by UUID.
        
        Args:
            uuid: Invoice subscription log's UUID
            
        Returns:
            Optional[InvoiceSubscriptionLog]: Invoice subscription log object if found, None otherwise
        """
        return self.db.query(InvoiceSubscriptionLog).filter(InvoiceSubscriptionLog.uuid == uuid).first()

    def create_invoice_subscription_log(self, invoice_subscription_log_data: InvoiceSubscriptionLogCreate) -> InvoiceSubscriptionLog:
        """
        Create a new invoice subscription log.
        
        Args:
            invoice_subscription_log_data: Invoice subscription log creation data
            
        Returns:
            InvoiceSubscriptionLog: Created invoice subscription log object
        """
        db_invoice_subscription_log = InvoiceSubscriptionLog(
            user_id=invoice_subscription_log_data.user_id,
            plan_id=invoice_subscription_log_data.plan_id,
            subscription_id=invoice_subscription_log_data.subscription_id,
            payment_id=invoice_subscription_log_data.payment_id,
            file_name=invoice_subscription_log_data.file_name,
            content=invoice_subscription_log_data.content,
            response=invoice_subscription_log_data.response,
            status=invoice_subscription_log_data.status
        )
        self.db.add(db_invoice_subscription_log)
        self.db.commit()
        self.db.refresh(db_invoice_subscription_log)
        return db_invoice_subscription_log

    def get_invoice_subscription_logs_paginated(
        self,
        skip: int = 0,
        limit: int = 20,
        order_by: str = "created_at",
        order_direction: str = "desc",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[InvoiceSubscriptionLog], int]:
        """
        Get invoice subscription logs with pagination, ordering, and date filtering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            order_by: Field to order by (default: created_at)
            order_direction: Order direction (asc or desc, default: desc)
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            tuple: (List of invoice subscription log objects, total count)
        """
        query = self.db.query(InvoiceSubscriptionLog)
        
        if start_date:
            query = query.filter(InvoiceSubscriptionLog.created_at >= start_date)
        
        if end_date:
            query = query.filter(InvoiceSubscriptionLog.created_at <= end_date)
        
        total = query.count()
        
        order_column = getattr(InvoiceSubscriptionLog, order_by, InvoiceSubscriptionLog.created_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        invoice_subscription_logs = query.offset(skip).limit(limit).all()
        
        return invoice_subscription_logs, total

    def update_invoice_subscription_log(
        self,
        invoice_subscription_log_id: int,
        file_name: Optional[str] = None,
        content: Optional[str] = None,
        response: Optional[str] = None,
        status: Optional[str] = None
    ) -> Optional[InvoiceSubscriptionLog]:
        """
        Update invoice subscription log with file_name, content, response, and status.
        
        Args:
            invoice_subscription_log_id: Invoice subscription log's internal ID
            file_name: File name to update
            content: Content to update
            response: Response message to update
            status: Status to update
            
        Returns:
            Optional[InvoiceSubscriptionLog]: Updated invoice subscription log object if successful, None otherwise
        """
        invoice_subscription_log = self.get_invoice_subscription_log_by_id(invoice_subscription_log_id)
        if invoice_subscription_log:
            if file_name is not None:
                invoice_subscription_log.file_name = file_name
            if content is not None:
                invoice_subscription_log.content = content
            if response is not None:
                invoice_subscription_log.response = response
            if status is not None:
                from app.models.invoice_subscription_log import InvoiceSubscriptionLogStatus
                invoice_subscription_log.status = InvoiceSubscriptionLogStatus(status)
            self.db.commit()
            self.db.refresh(invoice_subscription_log)
            return invoice_subscription_log
        return None












