from pydantic import BaseModel, field_validator, model_validator
from typing import Optional, Any, Dict
from datetime import datetime
from app.services.uuid_service import uuid_service


class BaseResponseSchema(BaseModel):
    """
    Base response schema that automatically handles UUID encoding.
    
    This schema provides a foundation for all response schemas that need
    to automatically encode UUIDs for API responses.
    """
    
    @model_validator(mode='before')
    @classmethod
    def encode_uuid_fields(cls, data):
        """
        Model validator that automatically encodes UUID fields.
        
        This validator processes the input data before model creation,
        replacing original UUIDs with encoded UUIDs for API responses.
        """
        if isinstance(data, dict):
            # If the dict has both uuid and encoded_uuid, use encoded_uuid as uuid
            if 'uuid' in data and 'encoded_uuid' in data:
                data['uuid'] = data['encoded_uuid']
                # Remove the encoded_uuid field to hide it from the response
                del data['encoded_uuid']
            # If only uuid exists, encode it
            elif 'uuid' in data and data['uuid']:
                try:
                    data['uuid'] = uuid_service.encode_uuid(data['uuid'])
                except (ValueError, TypeError):
                    # If encoding fails, keep the original UUID
                    pass
        return data

    class Config:
        from_attributes = True


class BaseModelResponse(BaseResponseSchema):
    """
    Base model response schema with common fields.
    
    This schema provides the common fields that all model responses should have,
    with automatic UUID encoding.
    """
    id: Optional[int] = None
    uuid: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class PaginatedResponse(BaseModel):
    """
    Base paginated response schema.
    """
    total: int
    page: int
    per_page: int
    total_pages: int

    class Config:
        from_attributes = True 