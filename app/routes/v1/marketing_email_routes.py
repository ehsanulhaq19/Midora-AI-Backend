from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.marketing_email_service import MarketingEmailService
from app.schemas.marketing_email import (
    MarketingEmailCreate, 
    MarketingEmailSuccessResponse
)

router = APIRouter()

@router.post("/", response_model=MarketingEmailSuccessResponse)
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
    
    if "success" in result and not result["success"]:
        raise HTTPException(
            status_code=result["error"]["status_code"],
            detail=result
        )
    
    return MarketingEmailSuccessResponse(
        message=result["message"],
        email=result["data"]["email"]
    )
