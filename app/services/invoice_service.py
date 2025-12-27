from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
import os
import asyncio
import io
import concurrent.futures

import logging

logger = logging.getLogger(__name__)

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    logger.warning("weasyprint not available, PDF generation will fail")

from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.invoice_subscription_repository import InvoiceSubscriptionRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.user_repository import UserRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.user_payment_method_repository import UserPaymentMethodRepository
from app.repositories.invoice_subscription_log_repository import InvoiceSubscriptionLogRepository
from app.schemas.invoice import InvoiceCreate, InvoiceSubscriptionCreate
from app.schemas.invoice_subscription_log import InvoiceSubscriptionLogCreate
from app.services.storage.storage_factory import StorageFactory
from app.core.config import settings
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_INVOICE_NOT_FOUND,
    ERROR_INVOICE_CREATION_FAILED,
    ERROR_FILE_STORAGE_ERROR
)
from app.models.invoice_subscription_log import InvoiceSubscriptionLogStatus
import json


def _run_async(coro):
    """
    Run an async coroutine from a sync context.
    Handles both cases: when there's a running event loop and when there isn't.
    
    Args:
        coro: The coroutine to run
        
    Returns:
        The result of the coroutine
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        # No running event loop, create a new one
        return asyncio.run(coro)
    else:
        # There's a running event loop, run in a separate thread with its own event loop
        def run_in_thread():
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            try:
                return new_loop.run_until_complete(coro)
            finally:
                new_loop.close()
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_in_thread)
            return future.result()


class InvoiceService:
    """
    Service class for invoice generation and management operations.
    
    This service handles invoice creation, PDF generation, and storage operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize InvoiceService with database session and dependencies.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.invoice_repo = InvoiceRepository(db)
        self.invoice_subscription_repo = InvoiceSubscriptionRepository(db)
        self.subscription_repo = SubscriptionRepository(db)
        self.plan_repo = SubscriptionPlanRepository(db)
        self.user_repo = UserRepository(db)
        self.payment_repo = PaymentRepository(db)
        self.user_payment_method_repo = UserPaymentMethodRepository(db)
        self.invoice_subscription_log_repo = InvoiceSubscriptionLogRepository(db)
        self.storage_service = StorageFactory.create_storage_service()
    
    def create_invoice_for_subscription(
        self,
        subscription_id: int,
        payment_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create an invoice for a subscription purchase or renewal.
        
        Args:
            subscription_id: Subscription ID
            payment_id: Payment ID (optional)
            
        Returns:
            Dict containing invoice creation result
        """
        invoice_log_id = None
        try:
            subscription = self.subscription_repo.get_subscription_by_id(subscription_id)
            if not subscription:
                return create_error_response(
                    "SUBSCRIPTION_NOT_FOUND",
                    "Subscription not found"
                )
            
            user = self.user_repo.get_user_by_id(subscription.user_id)
            if not user:
                return create_error_response(
                    "USER_NOT_FOUND",
                    "User not found"
                )
            
            plan = self.plan_repo.get_plan_by_id(subscription.plan_id)
            if not plan:
                return create_error_response(
                    "SUBSCRIPTION_PLAN_NOT_FOUND",
                    "Subscription plan not found"
                )
            
            payment = None
            if payment_id:
                payment = self.payment_repo.get_payment_by_id(payment_id)
            
            if not payment:
                payments = self.payment_repo.get_payments_by_subscription_id(subscription_id)
                if payments:
                    payment = payments[0]
            
            try:
                invoice_log_data = InvoiceSubscriptionLogCreate(
                    user_id=user.id,
                    plan_id=plan.id,
                    subscription_id=subscription.id,
                    payment_id=payment.id if payment else None,
                    file_name=None,
                    content=None,
                    response=None,
                    status=InvoiceSubscriptionLogStatus.PENDING.value
                )
                invoice_log = self.invoice_subscription_log_repo.create_invoice_subscription_log(invoice_log_data)
                invoice_log_id = invoice_log.id
            except Exception as log_error:
                logger.error(f"Error creating invoice subscription log: {str(log_error)}")
            
            user_payment_method = None
            if payment and payment.user_payment_method_id:
                user_payment_method = self.user_payment_method_repo.get_user_payment_method_by_id(
                    payment.user_payment_method_id
                )
            
            invoice_html = self._generate_invoice_html(
                subscription=subscription,
                user=user,
                plan=plan,
                payment=payment,
                user_payment_method=user_payment_method
            )
            
            invoice_filename = self._generate_invoice_filename(
                user_name=f"{user.first_name} {user.last_name}",
                plan_name=plan.name,
                invoice_date=datetime.utcnow()
            )
            
            if not WEASYPRINT_AVAILABLE:
                return create_error_response(
                    ERROR_FILE_STORAGE_ERROR,
                    "PDF generation requires weasyprint library. Please install it."
                )
            
            pdf_bytes = self._convert_html_to_pdf(invoice_html)
            
            if not pdf_bytes:
                return create_error_response(
                    ERROR_FILE_STORAGE_ERROR,
                    "Failed to convert invoice HTML to PDF"
                )
            
            upload_result = _run_async(
                self.storage_service.upload_file(
                    file_content=pdf_bytes,
                    filename=f"{invoice_filename}.pdf",
                    folder="invoices"
                )
            )
            
            if not upload_result.get("success"):
                return create_error_response(
                    ERROR_FILE_STORAGE_ERROR,
                    f"Failed to upload invoice: {upload_result.get('error_message', 'Unknown error')}"
                )
            
            file_path = upload_result.get("file_path")
            storage_type = settings.file_storage_type.lower()
            
            invoice_data = InvoiceCreate(
                file_name=f"{invoice_filename}.pdf",
                file_path=file_path,
                storage_type=storage_type,
                type="invoice"
            )
            
            db_invoice = self.invoice_repo.create_invoice(invoice_data)
            
            invoice_subscription_data = InvoiceSubscriptionCreate(
                invoice_id=db_invoice.id,
                subscription_id=subscription.id,
                user_id=user.id
            )
            
            db_invoice_subscription = self.invoice_subscription_repo.create_invoice_subscription(
                invoice_subscription_data
            )
            
            from app.schemas.invoice import InvoiceResponse
            from app.schemas.subscription import SubscriptionResponse
            
            invoice_response = InvoiceResponse(**db_invoice.to_dict())
            subscription_response = SubscriptionResponse(**subscription.to_dict())
            
            invoice_subscription_dict = db_invoice_subscription.to_dict()
            invoice_subscription_dict["invoice"] = invoice_response.model_dump(mode='json')
            invoice_subscription_dict["subscription"] = subscription_response.model_dump(mode='json')
            
            result_data = {
                "success": True,
                "data": {
                    "invoice": invoice_response.model_dump(mode='json'),
                    "invoice_subscription": invoice_subscription_dict
                },
                "message": "Invoice created successfully"
            }
            
            if invoice_log_id:
                try:
                    response_data = json.dumps(result_data.get("data", {}), default=str)
                    self.invoice_subscription_log_repo.update_invoice_subscription_log(
                        invoice_log_id,
                        file_name=db_invoice.file_name,
                        content=invoice_html[:10000] if invoice_html else None,
                        response=response_data,
                        status=InvoiceSubscriptionLogStatus.SUCCESS.value
                    )
                except Exception as log_error:
                    logger.error(f"Error updating invoice subscription log: {str(log_error)}")
            
            return result_data
            
        except Exception as e:
            logger.error(f"Error creating invoice: {str(e)}")
            
            if invoice_log_id:
                try:
                    self.invoice_subscription_log_repo.update_invoice_subscription_log(
                        invoice_log_id,
                        response=str(e),
                        status=InvoiceSubscriptionLogStatus.FAILED.value
                    )
                except Exception as log_error:
                    logger.error(f"Error updating invoice subscription log: {str(log_error)}")
            
            return create_error_response(
                ERROR_INVOICE_CREATION_FAILED,
                f"Failed to create invoice: {str(e)}"
            )
    
    def get_user_invoices(self, user_id: int) -> Dict[str, Any]:
        """
        Get all invoices for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing list of invoices with subscription details
        """
        try:
            invoices = self.invoice_repo.get_invoices_by_user_id(user_id)
            
            invoice_list = []
            for invoice in invoices:
                invoice_subscription = self.invoice_subscription_repo.get_invoice_subscription_by_invoice_id(
                    invoice.id
                )
                
                if invoice_subscription:
                    subscription = self.subscription_repo.get_subscription_by_id(
                        invoice_subscription.subscription_id
                    )
                    plan = None
                    if subscription:
                        plan = self.plan_repo.get_plan_by_id(subscription.plan_id)
                    
                    invoice_dict = invoice.to_dict()
                    invoice_subscription_dict = invoice_subscription.to_dict()
                    invoice_dict["subscription_id"] = invoice_subscription.subscription_id
                    invoice_dict["invoice_subscription_uuid"] = invoice_subscription_dict.get("encoded_uuid")
                    if subscription:
                        subscription_dict = subscription.to_dict()
                        invoice_dict["subscription_uuid"] = subscription_dict.get("encoded_uuid")
                        invoice_dict["billing_cycle"] = subscription.billing_cycle.value if subscription.billing_cycle else None
                    else:
                        invoice_dict["subscription_uuid"] = None
                        invoice_dict["billing_cycle"] = None
                    invoice_dict["plan_name"] = plan.name if plan else None
                    
                    if subscription:
                        payment = self.payment_repo.get_payments_by_subscription_id(subscription.id)
                        if payment:
                            invoice_dict["amount"] = float(payment[0].amount) if payment[0].amount else None
                        else:
                            invoice_dict["amount"] = None
                    else:
                        invoice_dict["amount"] = None
                    
                    invoice_list.append(invoice_dict)
            
            return {
                "success": True,
                "data": invoice_list,
                "message": "Invoices retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting user invoices: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get invoices: {str(e)}"
            )
    
    def _generate_invoice_html(
        self,
        subscription,
        user,
        plan,
        payment: Optional[Any] = None,
        user_payment_method: Optional[Any] = None
    ) -> str:
        """
        Generate invoice HTML from template.
        
        Args:
            subscription: Subscription object
            user: User object
            plan: SubscriptionPlan object
            payment: Payment object (optional)
            user_payment_method: UserPaymentMethod object (optional)
            
        Returns:
            str: Generated invoice HTML
        """
        template_dir = os.path.join(os.path.dirname(__file__), "..", "templates", "invoices")
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template("invoice.html")
        
        invoice_date = datetime.utcnow()
        invoice_number = f"INV-{subscription.id}-{invoice_date.strftime('%Y%m%d')}"
        
        period_start = subscription.current_period_start.strftime("%B %d, %Y") if subscription.current_period_start else "N/A"
        period_end = subscription.current_period_end.strftime("%B %d, %Y") if subscription.current_period_end else "N/A"
        
        price = float(plan.monthly_price) if subscription.billing_cycle.value == "MONTHLY" else float(plan.annual_price)
        
        payment_method = "Card"
        payment_status = "Succeeded"
        payment_provider_invoice_id = None
        discount_applied = None
        card_last_4_digits = None
        
        if payment:
            payment_method = payment.payment_method.value if payment.payment_method else "Card"
            payment_status = payment.status.value if payment.status else "Succeeded"
            payment_provider_invoice_id = payment.payment_provider_invoice_id
            discount_applied = float(payment.discount_applied) if payment.discount_applied else None
        
        if user_payment_method:
            card_last_4_digits = user_payment_method.last_4_digits
        
        user_name = f"{user.first_name} {user.last_name}"
        user_email = user.email
        
        html = template.render(
            invoice_number=invoice_number,
            invoice_date=invoice_date.strftime("%B %d, %Y"),
            user_name=user_name,
            user_email=user_email,
            user_address=None,
            plan_name=plan.name,
            billing_cycle=subscription.billing_cycle.value.title(),
            period_start=period_start,
            period_end=period_end,
            subscription_status=subscription.status.value.title(),
            unit_price=f"{price:.2f}",
            total_amount=f"{price:.2f}",
            discount_applied=f"{discount_applied:.2f}" if discount_applied else None,
            payment_method=payment_method,
            payment_status=payment_status,
            payment_provider_invoice_id=payment_provider_invoice_id,
            card_last_4_digits=card_last_4_digits,
            year=invoice_date.year
        )
        
        return html
    
    def _generate_invoice_filename(
        self,
        user_name: str,
        plan_name: str,
        invoice_date: datetime
    ) -> str:
        """
        Generate invoice filename in format: Invoice <user name> <plan name> <month> <year>
        
        Args:
            user_name: User's full name
            plan_name: Subscription plan name
            invoice_date: Invoice date
            
        Returns:
            str: Generated filename
        """
        month_name = invoice_date.strftime("%B")
        year = invoice_date.year
        
        safe_user_name = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in user_name).strip()
        safe_plan_name = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in plan_name).strip()
        
        filename = f"Invoice {safe_user_name} {safe_plan_name} {month_name} {year}"
        return filename
    
    def _convert_html_to_pdf(self, html_content: str) -> Optional[bytes]:
        """
        Convert HTML content to PDF bytes.
        
        Args:
            html_content: HTML content as string
            
        Returns:
            Optional[bytes]: PDF bytes if successful, None otherwise
        """
        try:
            if not WEASYPRINT_AVAILABLE:
                logger.error("weasyprint is not available")
                return None
            
            pdf_buffer = io.BytesIO()
            
            html_content_cleaned = self._clean_html_for_pdf(html_content)
            
            html_doc = HTML(string=html_content_cleaned)
            html_doc.write_pdf(pdf_buffer)
            pdf_bytes = pdf_buffer.getvalue()
            pdf_buffer.close()
            
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"Error converting HTML to PDF: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _clean_html_for_pdf(self, html_content: str) -> str:
        """
        Clean HTML content to make it PDF-compatible by removing unsupported CSS.
        
        Args:
            html_content: Original HTML content
            
        Returns:
            str: Cleaned HTML content
        """
        import re
        
        html_content = re.sub(
            r'display:\s*flex;?',
            'display: block;',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'justify-content:\s*[^;]+;?',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'align-items:\s*[^;]+;?',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'flex:\s*[^;]+;?',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'linear-gradient\([^)]+\)',
            '#f0fdf4',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'background:\s*linear-gradient\([^)]+\)',
            'background: #f0fdf4',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'-webkit-font-smoothing:\s*[^;]+;?',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'-moz-osx-font-smoothing:\s*[^;]+;?',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        html_content = re.sub(
            r'@media\s+[^{]+\{[^}]+\}',
            '',
            html_content,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        return html_content
    
    def get_invoice_pdf(
        self,
        invoice_subscription_uuid: str,
        user_id: int
    ) -> Dict[str, Any]:
        """
        Get invoice PDF file for download.
        
        Args:
            invoice_subscription_uuid: Encoded invoice subscription UUID
            user_id: User ID for authorization check
            
        Returns:
            Dict containing invoice PDF file data
        """
        try:
            from app.services.uuid_service import uuid_service
            
            decoded_uuid = uuid_service.decode_uuid(invoice_subscription_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid invoice subscription UUID provided"
                )
            
            invoice_subscription = self.invoice_subscription_repo.get_invoice_subscription_by_uuid(decoded_uuid)
            if not invoice_subscription:
                return create_error_response(
                    ERROR_INVOICE_NOT_FOUND,
                    "Invoice subscription not found"
                )
            
            if invoice_subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only access your own invoices"
                )
            
            invoice = self.invoice_repo.get_invoice_by_id(invoice_subscription.invoice_id)
            if not invoice:
                return create_error_response(
                    ERROR_INVOICE_NOT_FOUND,
                    "Invoice not found"
                )
            
            pdf_content = _run_async(
                self.storage_service.download_file(invoice.file_path)
            )
            
            if not pdf_content:
                return create_error_response(
                    ERROR_FILE_STORAGE_ERROR,
                    "Failed to download invoice file"
                )
            
            return {
                "success": True,
                "data": {
                    "file_content": pdf_content,
                    "file_name": invoice.file_name,
                    "content_type": "application/pdf"
                },
                "message": "Invoice PDF retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting invoice PDF: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get invoice PDF: {str(e)}"
            )

