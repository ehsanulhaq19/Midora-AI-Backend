from sqlalchemy.orm import Session
from app.models.marketing_email import MarketingEmail
from app.schemas.marketing_email import MarketingEmailCreate
from typing import Optional

class MarketingEmailRepository:
    """
    Repository class for marketing email-related database operations.
    
    This repository handles database interactions for marketing email creation
    and email existence checking.
    """
    
    def __init__(self, db: Session):
        """
        Initialize MarketingEmailRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_marketing_email(self, marketing_email_data: MarketingEmailCreate) -> MarketingEmail:
        """
        Create a new marketing email record.
        
        Args:
            marketing_email_data: Marketing email creation data
            
        Returns:
            MarketingEmail: Created marketing email instance
        """
        marketing_email = MarketingEmail(
            email=marketing_email_data.email,
            source=marketing_email_data.source,
            notes=marketing_email_data.notes
        )
        self.db.add(marketing_email)
        self.db.commit()
        self.db.refresh(marketing_email)
        return marketing_email

    def get_marketing_email_by_email(self, email: str) -> Optional[MarketingEmail]:
        """
        Get marketing email by email address.
        
        Args:
            email: Email address
            
        Returns:
            Optional[MarketingEmail]: Marketing email object if found, None otherwise
        """
        return self.db.query(MarketingEmail).filter(MarketingEmail.email == email).first()
