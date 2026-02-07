"""
Report Generation Service

Orchestrates report generation, file creation, and storage.
"""

from datetime import datetime
from typing import Dict, Any, Optional
import os
from sqlalchemy.orm import Session
from app.models import Report, ReportStatus, ReportFormat
from app.repositories.report_repository import ReportRepository
from app.services.reports.user_growth_report_service import UserGrowthReportService
from app.services.reports.subscription_revenue_report_service import SubscriptionRevenueReportService
from app.services.reports.ai_usage_report_service import AiUsageReportService
from app.constants.report_constants import validate_report_type_and_sub_type, REPORT_DETAILS
from app.services.storage.storage_factory import StorageFactory
from app.core.config import settings


class ReportGenerationService:
    """
    Service for orchestrating report generation workflow.
    
    Handles report data generation, file creation, and database updates.
    """

    REPORT_SERVICE_MAP = {
        "user_account": {
            "user_growth": UserGrowthReportService,
            "active_vs_inactive_users": UserGrowthReportService,
            "user_type_breakdown": UserGrowthReportService,
        },
        "subscription_revenue": {
            "subscription_overview": SubscriptionRevenueReportService,
            "revenue_report": SubscriptionRevenueReportService,
            "mrr_arr": SubscriptionRevenueReportService,
            "payment_failures": SubscriptionRevenueReportService,
        },
        "ai_usage": {
            "overall_ai_usage": AiUsageReportService,
            "model_wise_usage": AiUsageReportService,
            "user_wise_consumption": AiUsageReportService,
            "category_wise_usage": AiUsageReportService,
        },
        "cost_profitability": {
            "ai_cost_report": AiUsageReportService,
            "high_cost_users": AiUsageReportService,
        },
        "growth_product": {
            "conversion_funnel": UserGrowthReportService,
            "retention_analysis": UserGrowthReportService,
        }
    }

    def __init__(self, db: Session):
        """
        Initialize the Report Generation Service.
        
        Args:
            db (Session): Database session
        """
        self.db = db
        self.storage_service = None

    async def generate_report(
        self,
        report_type: str,
        report_sub_type: str,
        date_range_start: datetime,
        date_range_end: datetime,
        format: str,
        created_by_user_id: int
    ) -> Dict[str, Any]:
        """
        Generate a complete report with specified parameters.
        
        Args:
            report_type (str): Type of report
            report_sub_type (str): Sub-type of report
            date_range_start (datetime): Start date
            date_range_end (datetime): End date
            format (str): Output format (csv, xlsx, docx, pdf)
            created_by_user_id (int): User ID creating the report
            
        Returns:
            Dict[str, Any]: Generated report with metadata
        """
        try:
            if not validate_report_type_and_sub_type(report_type, report_sub_type):
                raise ValueError(f"Invalid report type or sub-type combination")

            report_name = self._generate_report_name(
                report_type,
                report_sub_type,
                date_range_start,
                date_range_end
            )

            report_data = await self._get_report_data(
                report_type,
                report_sub_type,
                date_range_start,
                date_range_end
            )

            logo_base64 = self._load_logo()

            html_content = self._generate_html_content(
                report_name,
                report_type,
                report_sub_type,
                report_data,
                logo_base64
            )

            file_path = await self._save_report_files(
                report_name,
                html_content,
                format
            )

            report_record = self._create_report_record(
                report_name=report_name,
                report_type=report_type,
                report_sub_type=report_sub_type,
                created_by=created_by_user_id,
                format=format,
                path=file_path,
                date_range_start=date_range_start,
                date_range_end=date_range_end
            )

            return {
                "success": True,
                "report": report_record.to_dict(),
                "message": f"Report '{report_name}' generated successfully"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to generate report: {str(e)}"
            }

    def _generate_report_name(
        self,
        report_type: str,
        report_sub_type: str,
        start_date: datetime,
        end_date: datetime
    ) -> str:
        """
        Generate a descriptive report name.
        
        Args:
            report_type (str): Report type
            report_sub_type (str): Report sub-type
            start_date (datetime): Start date
            end_date (datetime): End date
            
        Returns:
            str: Generated report name
        """
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        report_type_label = REPORT_DETAILS.get(report_type, {}).get("label", report_type).replace(" ", "_")
        
        for sub_info in REPORT_DETAILS.get(report_type, {}).get("sub_types", []):
            if sub_info["sub_type"] == report_sub_type:
                sub_type_label = sub_info["label"].replace(" ", "_")
                break
        else:
            sub_type_label = report_sub_type

        return f"{report_type_label}_{sub_type_label}_{start_str}_{end_str}_{timestamp}"

    async def _get_report_data(
        self,
        report_type: str,
        report_sub_type: str,
        date_range_start: datetime,
        date_range_end: datetime
    ) -> Dict[str, Any]:
        """
        Get report data using appropriate service.
        
        Args:
            report_type (str): Report type
            report_sub_type (str): Report sub-type
            date_range_start (datetime): Start date
            date_range_end (datetime): End date
            
        Returns:
            Dict[str, Any]: Report data
        """
        if report_type not in self.REPORT_SERVICE_MAP:
            raise ValueError(f"Unknown report type: {report_type}")

        if report_sub_type not in self.REPORT_SERVICE_MAP[report_type]:
            raise ValueError(f"Unknown report sub-type: {report_sub_type}")

        service_class = self.REPORT_SERVICE_MAP[report_type][report_sub_type]
        service = service_class(self.db)

        return await service.generate_report_data(date_range_start, date_range_end)

    def _load_logo(self) -> Optional[str]:
        """
        Load logo file as base64.
        
        Returns:
            Optional[str]: Base64 encoded logo or None
        """
        logo_path = os.path.join(
            settings.project_root,
            "public",
            "logo",
            "app_logo.svg"
        )

        if os.path.exists(logo_path):
            from app.services.reports.base_report_service import BaseReportService
            return BaseReportService.encode_logo_to_base64(logo_path)

        return None

    def _generate_html_content(
        self,
        report_name: str,
        report_type: str,
        report_sub_type: str,
        report_data: Dict[str, Any],
        logo_base64: Optional[str]
    ) -> str:
        """
        Generate HTML content for report.
        
        Args:
            report_name (str): Report name
            report_type (str): Report type
            report_sub_type (str): Report sub-type
            report_data (Dict[str, Any]): Report data
            logo_base64 (Optional[str]): Base64 logo
            
        Returns:
            str: HTML content
        """
        service_class = self.REPORT_SERVICE_MAP[report_type][report_sub_type]
        service = service_class(self.db)

        return service.generate_html(
            report_name=report_name,
            report_type=report_type,
            report_sub_type=report_sub_type,
            report_data=report_data,
            logo_base64=logo_base64
        )

    async def _save_report_files(
        self,
        report_name: str,
        html_content: str,
        format: str
    ) -> str:
        """
        Save report files to storage in the specified format.
        
        Args:
            report_name (str): Report name
            html_content (str): HTML content
            format (str): Report format (pdf, csv, xlsx, docx, html)
            
        Returns:
            str: File path in storage
        """
        try:
            from app.services.file_write.file_write_service import FileWriteService
            
            # Initialize file write service
            file_write_service = FileWriteService(self.db)
            
            # Write content to file in specified format
            write_result = await file_write_service.write_content_to_file(
                content=html_content,
                file_format=format,
                base_filename=report_name
            )
            
            if not write_result.get("success"):
                raise Exception(write_result.get("error", "Failed to write report file"))
            
            # Get the file path from storage result
            file_path = write_result.get("data", {}).get("file_path")
            
            if not file_path:
                raise Exception("No file path returned from file write service")
            
            return file_path

        except Exception as e:
            raise Exception(f"Failed to save report files: {str(e)}")

    def _create_report_record(
        self,
        report_name: str,
        report_type: str,
        report_sub_type: str,
        created_by: int,
        format: str,
        path: str,
        date_range_start: datetime,
        date_range_end: datetime
    ) -> Report:
        """
        Create report record in database.
        
        Args:
            report_name (str): Report name
            report_type (str): Report type
            report_sub_type (str): Report sub-type
            created_by (int): Creator user ID
            format (str): Report format
            path (str): File path
            date_range_start (datetime): Date range start
            date_range_end (datetime): Date range end
            
        Returns:
            Report: Created report instance
        """
        report_data = {
            "name": report_name,
            "report_type": report_type,
            "report_sub_type": report_sub_type,
            "created_by": created_by,
            "format": format,
            "path": path,
            "status": ReportStatus.SUCCESS.value,
            "date_range_start": date_range_start,
            "date_range_end": date_range_end,
            "is_deleted": False
        }

        return ReportRepository.create(self.db, report_data)

