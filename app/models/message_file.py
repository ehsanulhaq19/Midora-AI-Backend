from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class MessageFile(BaseModel):
    """
    MessageFile model representing the relationship between messages and files.
    
    This model creates a many-to-many relationship between messages and files,
    allowing messages to have multiple file attachments and files to be
    associated with multiple messages.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    """
    __tablename__ = "message_files"

    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)

    message = relationship("Message", back_populates="message_files")
    file = relationship("File", back_populates="message_files")

    def __repr__(self):
        """
        String representation of the MessageFile instance.
        
        Returns:
            str: String representation with class name, id, message_id, and file_id
        """
        return f"<MessageFile(id={self.id}, message_id={self.message_id}, file_id={self.file_id})>"

    def to_dict(self):
        """
        Convert MessageFile instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing message file fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        message_file_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "message_id": self.message_id,
            "file_id": self.file_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return message_file_dict
