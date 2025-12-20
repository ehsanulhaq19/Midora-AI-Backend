from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.invoice_service import InvoiceService
from app.utils.response_handler import create_success_response, raise_http_exception
from app.constants.error_types import ERROR_UNAUTHORIZED, ERROR_INVOICE_NOT_FOUND

router = APIRouter()
security = HTTPBearer()


@router.get("", summary="Get user subscription invoices")
async def get_user_subscription_invoices(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all subscription invoices for the authenticated user.
    
    This endpoint returns a list of all invoices associated with the user's subscriptions.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing list of invoices with subscription details
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="INVOICE_001"
        )
    
    invoice_service = InvoiceService(db)
    
    result = invoice_service.get_user_invoices(
        user_id=user_info.get("user_id") or user_info.get("id")
    )
    
    if not result.get("success"):
        raise_http_exception(
            error_type=result.get("error_type", ERROR_INVOICE_NOT_FOUND),
            custom_message=result.get("error_message", "Failed to retrieve invoices"),
            error_id=result.get("error_id", "INVOICE_002")
        )
    
    return create_success_response(result["data"])


@router.get("/{invoice_subscription_uuid}/download", summary="Download invoice PDF")
async def download_invoice_pdf(
    invoice_subscription_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Download invoice PDF file by invoice subscription UUID.
    
    This endpoint allows authenticated users to download their invoice PDF files.
    The user must be the owner of the invoice subscription.
    
    Args:
        invoice_subscription_uuid: Encoded invoice subscription UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        PDF file response
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="INVOICE_DOWNLOAD_001"
        )
    
    invoice_service = InvoiceService(db)
    
    result = invoice_service.get_invoice_pdf(
        invoice_subscription_uuid=invoice_subscription_uuid,
        user_id=user_info.get("user_id") or user_info.get("id")
    )
    
    if not result.get("success"):
        raise_http_exception(
            error_type=result.get("error_type", ERROR_INVOICE_NOT_FOUND),
            custom_message=result.get("error_message", "Failed to retrieve invoice PDF"),
            error_id=result.get("error_id", "INVOICE_DOWNLOAD_002")
        )
    
    file_data = result["data"]
    file_content = file_data["file_content"]
    file_name = file_data["file_name"]
    
    return Response(
        content=file_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{file_name}"'
        }
    )

