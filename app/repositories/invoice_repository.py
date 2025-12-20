from sqlalchemy.orm import Session
from app.models.invoice import Invoice
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate
from typing import Optional, List


class InvoiceRepository:
    """
    Repository class for invoice-related database operations.
    
    This repository handles all database interactions for invoice management,
    including CRUD operations and invoice-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize InvoiceRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_invoice_by_id(self, invoice_id: int) -> Optional[Invoice]:
        """
        Get invoice by internal ID.
        
        Args:
            invoice_id: Invoice's internal ID
            
        Returns:
            Optional[Invoice]: Invoice object if found, None otherwise
        """
        return self.db.query(Invoice).filter(Invoice.id == invoice_id).first()

    def get_invoice_by_uuid(self, uuid: str) -> Optional[Invoice]:
        """
        Get invoice by UUID.
        
        Args:
            uuid: Invoice's UUID
            
        Returns:
            Optional[Invoice]: Invoice object if found, None otherwise
        """
        return self.db.query(Invoice).filter(Invoice.uuid == uuid).first()

    def get_invoices_by_user_id(self, user_id: int) -> List[Invoice]:
        """
        Get all invoices for a specific user through invoice_subscriptions.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[Invoice]: List of invoice objects for the user
        """
        from app.models.invoice_subscription import InvoiceSubscription
        return self.db.query(Invoice).join(
            InvoiceSubscription, Invoice.id == InvoiceSubscription.invoice_id
        ).filter(InvoiceSubscription.user_id == user_id).order_by(Invoice.created_at.desc()).all()

    def create_invoice(self, invoice_data: InvoiceCreate) -> Invoice:
        """
        Create a new invoice.
        
        Args:
            invoice_data: Invoice creation data
            
        Returns:
            Invoice: Created invoice object
        """
        db_invoice = Invoice(
            file_name=invoice_data.file_name,
            file_path=invoice_data.file_path,
            storage_type=invoice_data.storage_type,
            type=invoice_data.type
        )
        self.db.add(db_invoice)
        self.db.commit()
        self.db.refresh(db_invoice)
        return db_invoice

    def update_invoice(self, invoice_id: int, update_data: InvoiceUpdate) -> Optional[Invoice]:
        """
        Update invoice with provided data.
        
        Args:
            invoice_id: Invoice's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[Invoice]: Updated invoice object if successful, None otherwise
        """
        invoice = self.get_invoice_by_id(invoice_id)
        if invoice:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(invoice, field):
                    setattr(invoice, field, value)
            self.db.commit()
            self.db.refresh(invoice)
            return invoice
        return None

    def delete_invoice(self, invoice_id: int) -> bool:
        """
        Delete invoice by ID.
        
        Args:
            invoice_id: Invoice's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        invoice = self.get_invoice_by_id(invoice_id)
        if invoice:
            self.db.delete(invoice)
            self.db.commit()
            return True
        return False

