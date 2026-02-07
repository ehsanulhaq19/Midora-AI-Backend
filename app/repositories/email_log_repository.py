from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from app.models.email_log import EmailLog
from app.schemas.email_log import EmailLogCreate
from typing import Optional, List, Tuple
from datetime import datetime


class EmailLogRepository:
    """
    Repository class for email log-related database operations.
    
    This repository handles all database interactions for email log management,
    including CRUD operations and email log-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize EmailLogRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_email_log_by_id(self, email_log_id: int) -> Optional[EmailLog]:
        """
        Get email log by internal ID.
        
        Args:
            email_log_id: Email log's internal ID
            
        Returns:
            Optional[EmailLog]: Email log object if found, None otherwise
        """
        return self.db.query(EmailLog).filter(EmailLog.id == email_log_id).first()

    def get_email_log_by_uuid(self, uuid: str) -> Optional[EmailLog]:
        """
        Get email log by UUID.
        
        Args:
            uuid: Email log's UUID
            
        Returns:
            Optional[EmailLog]: Email log object if found, None otherwise
        """
        return self.db.query(EmailLog).filter(EmailLog.uuid == uuid).first()

    def create_email_log(self, email_log_data: EmailLogCreate) -> EmailLog:
        """
        Create a new email log.
        
        Args:
            email_log_data: Email log creation data
            
        Returns:
            EmailLog: Created email log object
        """
        db_email_log = EmailLog(
            to_email=email_log_data.to_email,
            from_email=email_log_data.from_email,
            subject=email_log_data.subject,
            message=email_log_data.message,
            response=email_log_data.response,
            status=email_log_data.status
        )
        self.db.add(db_email_log)
        self.db.commit()
        self.db.refresh(db_email_log)
        return db_email_log

    def get_email_logs_paginated(
        self,
        skip: int = 0,
        limit: int = 20,
        order_by: str = "created_at",
        order_direction: str = "desc",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[EmailLog], int]:
        """
        Get email logs with pagination, ordering, and date filtering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            order_by: Field to order by (default: created_at)
            order_direction: Order direction (asc or desc, default: desc)
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            tuple: (List of email log objects, total count)
        """
        query = self.db.query(EmailLog)
        
        if start_date:
            query = query.filter(EmailLog.created_at >= start_date)
        
        if end_date:
            query = query.filter(EmailLog.created_at <= end_date)
        
        total = query.count()
        
        order_column = getattr(EmailLog, order_by, EmailLog.created_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        email_logs = query.offset(skip).limit(limit).all()
        
        return email_logs, total

    def update_email_log(self, email_log_id: int, response: Optional[str] = None, status: Optional[str] = None) -> Optional[EmailLog]:
        """
        Update email log with response and status.
        
        Args:
            email_log_id: Email log's internal ID
            response: Response message to update
            status: Status to update
            
        Returns:
            Optional[EmailLog]: Updated email log object if successful, None otherwise
        """
        email_log = self.get_email_log_by_id(email_log_id)
        if email_log:
            if response is not None:
                email_log.response = response
            if status is not None:
                from app.models.email_log import EmailLogStatus
                email_log.status = EmailLogStatus(status)
            self.db.commit()
            self.db.refresh(email_log)
            return email_log
        return None












