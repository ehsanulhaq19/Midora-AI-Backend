from sqlalchemy import Column, String, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class InvoiceType(str, enum.Enum):
    """
    Enum for invoice type.
    """
    INVOICE = "invoice"
    DEFAULT = "default"


class Invoice(BaseModel):
    """
    Invoice model representing invoice documents.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains invoice-specific fields like file_name, file_path, storage_type, and type.
    """
    __tablename__ = "invoices"

    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    storage_type = Column(String, nullable=False)
    type = Column(SQLEnum(InvoiceType), nullable=False, default=InvoiceType.INVOICE)

    invoice_subscriptions = relationship("InvoiceSubscription", back_populates="invoice")

    def __repr__(self):
        """
        String representation of the Invoice instance.
        
        Returns:
            str: String representation with class name, id, and file_name
        """
        return f"<Invoice(id={self.id}, file_name={self.file_name}, storage_type={self.storage_type})>"

    def to_dict(self):
        """
        Convert Invoice instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing invoice fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        invoice_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "file_name": self.file_name,
            "file_path": self.file_path,
            "storage_type": self.storage_type,
            "type": self.type.value if self.type else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return invoice_dict

