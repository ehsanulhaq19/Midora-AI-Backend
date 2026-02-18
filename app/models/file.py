from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class File(BaseModel):
    """
    File model representing uploaded files in the system.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains file-specific fields like filename, extension, type, size, and path.
    """
    __tablename__ = "files"

    filename = Column(String, nullable=False, index=True)
    file_extension = Column(String, nullable=False, index=True)
    file_type = Column(String, nullable=False, index=True)
    file_size = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    storage_type = Column(String, index=True, default="offline")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="files")
    message_files = relationship("MessageFile", back_populates="file", cascade="all, delete-orphan")

    def __repr__(self):
        """
        String representation of the File instance.
        
        Returns:
            str: String representation with class name, id, and filename
        """
        return f"<File(id={self.id}, filename={self.filename}, size={self.file_size})>"

    def to_dict(self):
        """
        Convert File instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing file fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        file_dict = {
            "id": base_dict["id"],
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "filename": self.filename,
            "file_extension": self.file_extension,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "file_path": self.file_path,
            "storage_type": self.storage_type,
            "user_id": self.user_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return file_dict
