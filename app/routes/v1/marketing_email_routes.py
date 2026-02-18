from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.marketing_email_service import MarketingEmailService
from app.schemas.marketing_email import (
    MarketingEmailCreate, 
    MarketingEmailResponse
)
from app.schemas.response import SuccessResponse, SimpleSuccessResponse
from app.utils.response_handler import handle_service_response, create_message_response

router = APIRouter()

@router.post("/", response_model=SuccessResponse[MarketingEmailResponse])
async def create_marketing_email(
    marketing_email_data: MarketingEmailCreate, 
    db: Session = Depends(get_db)
):
    """
    Create a new marketing email record.
    
    This endpoint allows public access for collecting emails from marketing landing pages.
    No authentication required for this endpoint.
    """
    marketing_email_service = MarketingEmailService(db)
    result = marketing_email_service.create_marketing_email(marketing_email_data)
    
    # Handle service response and get the data
    marketing_email_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": marketing_email_data
    }
