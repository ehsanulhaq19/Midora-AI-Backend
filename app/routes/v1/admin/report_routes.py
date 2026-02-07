"""
Report Admin Routes

API endpoints for report generation, retrieval, and management.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
import os
import io

from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.uuid_service import uuid_service
from app.services.reports.report_generation_service import ReportGenerationService
from app.repositories.report_repository import ReportRepository
from app.schemas.report import (
    ReportResponse, ReportListResponse, ReportTypeResponse,
    ReportPaginatedResponse, ReportCreate
)
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_INVALID_REPORT_TYPE,
    ERROR_INVALID_REPORT_SUB_TYPE,
    ERROR_INVALID_DATE_RANGE,
    ERROR_INVALID_REPORT_FORMAT,
    ERROR_REPORT_NOT_FOUND,
    ERROR_REPORT_GENERATION_FAILED,
    ERROR_REPORT_ACCESS_DENIED,
)
from app.constants.error_messages import ERROR_MESSAGES
from app.constants.report_constants import validate_report_type_and_sub_type, get_report_types, get_report_sub_types

router = APIRouter()
security = HTTPBearer()


@router.post("/generate", response_model=SuccessResponse)
async def generate_report(
    request: ReportCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    """
    Generate a new report.
    
    Requires admin role. Validates report parameters, generates report data,
    and saves report to storage.
    
    Args:
        request (ReportCreate): Report generation parameters (report_type, report_sub_type, date_range_start, date_range_end, format)
        credentials: Bearer token
        db (Session): Database session
        
    Returns:
        SuccessResponse: Generated report details (ReportResponse)
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        if not validate_report_type_and_sub_type(request.report_type, request.report_sub_type):
            if request.report_type not in get_report_types():
                raise_http_exception(ERROR_INVALID_REPORT_TYPE, ERROR_MESSAGES[ERROR_INVALID_REPORT_TYPE], 400)
            else:
                raise_http_exception(ERROR_INVALID_REPORT_SUB_TYPE, ERROR_MESSAGES[ERROR_INVALID_REPORT_SUB_TYPE], 400)

        if request.format not in ["csv", "xlsx", "docx", "pdf"]:
            raise_http_exception(ERROR_INVALID_REPORT_FORMAT, ERROR_MESSAGES[ERROR_INVALID_REPORT_FORMAT], 400)

        try:
            start_date = datetime.strptime(request.date_range_start, "%Y-%m-%d")
            end_date = datetime.strptime(request.date_range_end, "%Y-%m-%d")

            if start_date >= end_date:
                raise_http_exception(ERROR_INVALID_DATE_RANGE, ERROR_MESSAGES[ERROR_INVALID_DATE_RANGE], 400)

        except ValueError:
            raise_http_exception(ERROR_INVALID_DATE_RANGE, ERROR_MESSAGES[ERROR_INVALID_DATE_RANGE], 400)
        
        generation_service = ReportGenerationService(db)
        result = await generation_service.generate_report(
            report_type=request.report_type,
            report_sub_type=request.report_sub_type,
            date_range_start=start_date,
            date_range_end=end_date,
            format=request.format,
            created_by_user_id=user_info["id"]
        )

        if not result.get("success"):
            raise_http_exception(ERROR_REPORT_GENERATION_FAILED, result.get("message", ERROR_MESSAGES[ERROR_REPORT_GENERATION_FAILED]), 500)

        report_schema = ReportResponse.model_validate(result["report"])
        return SuccessResponse(
            success=True,
            data=report_schema.model_dump(exclude_none=False),
            message=result.get("message", "Report generated successfully")
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Report generation failed: {str(e)}", 500)


@router.get("/list", response_model=SuccessResponse)
async def get_reports(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of records to return"),
    sort_by: str = Query("created_at", description="Sort by field (created_at, name, status, created_by)"),
    sort_order: str = Query("desc", description="Sort order (asc or desc)"),
    report_type: Optional[str] = Query(None, description="Filter by report type"),
    report_sub_type: Optional[str] = Query(None, description="Filter by report sub-type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    created_by_encoded_uuid: Optional[str] = Query(None, description="Filter by creator (encoded UUID)"),
    date_range_start: Optional[str] = Query(None, description="Filter by date range start (YYYY-MM-DD)"),
    date_range_end: Optional[str] = Query(None, description="Filter by date range end (YYYY-MM-DD)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    """
    Get list of reports with filtering and sorting.
    
    Requires admin role. Returns paginated list of reports based on specified filters.
    
    Args:
        skip (int): Number of records to skip
        limit (int): Number of records to return
        sort_by (str): Field to sort by
        sort_order (str): Sort order direction
        report_type (str): Filter by report type
        report_sub_type (str): Filter by report sub-type
        status (str): Filter by status
        created_by_encoded_uuid (str): Filter by creator (encoded UUID)
        date_range_start (str): Filter start date
        date_range_end (str): Filter end date
        credentials: Bearer token
        db (Session): Database session
        
    Returns:
        SuccessResponse: Paginated list of reports (ReportPaginatedResponse)
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        created_by_user_id = None
        if created_by_encoded_uuid:
            try:
                created_by_user_id = uuid_service.decode_uuid(created_by_encoded_uuid)
            except:
                raise_http_exception(ERROR_INVALID_ENCODED_UUID, ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID], 400)

        filter_date_range_start = None
        filter_date_range_end = None

        if date_range_start:
            try:
                filter_date_range_start = datetime.strptime(date_range_start, "%Y-%m-%d")
            except ValueError:
                raise_http_exception(ERROR_INVALID_DATE_RANGE, ERROR_MESSAGES[ERROR_INVALID_DATE_RANGE], 400)

        if date_range_end:
            try:
                filter_date_range_end = datetime.strptime(date_range_end, "%Y-%m-%d")
            except ValueError:
                raise_http_exception(ERROR_INVALID_DATE_RANGE, ERROR_MESSAGES[ERROR_INVALID_DATE_RANGE], 400)

        total_count, reports = ReportRepository.get_all(
            db=db,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            sort_order=sort_order,
            report_type=report_type,
            report_sub_type=report_sub_type,
            status=status,
            created_by=created_by_user_id,
            date_range_start=filter_date_range_start,
            date_range_end=filter_date_range_end
        )

        # Convert ORM objects to dictionaries for schema validation
        report_dicts = [report.to_dict() for report in reports]
        report_list = [ReportListResponse.model_validate(report_dict) for report_dict in report_dicts]
        paginated_response = ReportPaginatedResponse(
            reports=report_list,
            total_count=total_count,
            skip=skip,
            limit=limit
        )

        return SuccessResponse(
            success=True,
            data=paginated_response.model_dump(),
            message="Reports retrieved successfully"
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Failed to retrieve reports: {str(e)}", 500)


@router.get("/{report_encoded_uuid}", response_model=SuccessResponse)
async def get_report(
    report_encoded_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    """
    Get a specific report by UUID.
    
    Requires admin role. Returns full details of the specified report.
    
    Args:
        report_encoded_uuid (str): Encoded report UUID
        credentials: Bearer token
        db (Session): Database session
        
    Returns:
        SuccessResponse: Report details (ReportResponse)
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        try:
            report_uuid = uuid_service.decode_uuid(report_encoded_uuid)
        except:
            raise_http_exception(ERROR_INVALID_ENCODED_UUID, ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID], 400)

        report = ReportRepository.get_by_uuid(db, report_uuid)
        if not report:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, ERROR_MESSAGES[ERROR_REPORT_NOT_FOUND], 404)

        report_schema = ReportResponse.model_validate(report)
        return SuccessResponse(
            success=True,
            data=report_schema.model_dump(exclude_none=False),
            message="Report retrieved successfully"
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Failed to retrieve report: {str(e)}", 500)


@router.delete("/{report_encoded_uuid}", response_model=SuccessResponse)
async def delete_report(
    report_encoded_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    """
    Soft delete a report.
    
    Requires admin role. Marks the report as deleted without removing it from database.
    
    Args:
        report_encoded_uuid (str): Encoded report UUID
        credentials: Bearer token
        db (Session): Database session
        
    Returns:
        SuccessResponse: Confirmation of deletion
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        try:
            report_uuid = uuid_service.decode_uuid(report_encoded_uuid)
        except:
            raise_http_exception(ERROR_INVALID_ENCODED_UUID, ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID], 400)

        report = ReportRepository.get_by_uuid(db, report_uuid)
        if not report:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, ERROR_MESSAGES[ERROR_REPORT_NOT_FOUND], 404)

        ReportRepository.soft_delete(db, report)

        return SuccessResponse(
            success=True,
            data={"message": "Report deleted successfully"},
            message="Report deleted successfully"
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Failed to delete report: {str(e)}", 500)


@router.get("/types/available", response_model=SuccessResponse)
async def get_available_report_types(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    """
    Get list of available report types and their sub-types.
    
    Requires admin role. Returns all available report types with their sub-types.
    
    Args:
        credentials: Bearer token
        
    Returns:
        SuccessResponse: Available report types (List[ReportTypeResponse])
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        report_types = get_report_types()
        types_data = []

        for report_type in report_types:
            sub_types = get_report_sub_types(report_type)
            type_response = ReportTypeResponse(
                type=report_type,
                sub_types=sub_types
            )
            types_data.append(type_response)

        return SuccessResponse(
            success=True,
            data=[t.model_dump() for t in types_data],
            message="Available report types retrieved successfully"
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Failed to retrieve report types: {str(e)}", 500)


@router.get("/download/{report_encoded_uuid}")
async def download_report(
    report_encoded_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Download a generated report file.
    
    Requires admin role. Downloads the report file from storage
    (S3 or local storage based on configuration).
    
    Args:
        report_encoded_uuid (str): Encoded report UUID
        credentials: Bearer token
        db (Session): Database session
        
    Returns:
        FileResponse: The report file to download
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(ERROR_INVALID_TOKEN, ERROR_MESSAGES[ERROR_INVALID_TOKEN], 401)

        try:
            report_uuid = uuid_service.decode_uuid(report_encoded_uuid)
        except:
            raise_http_exception(ERROR_INVALID_ENCODED_UUID, ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID], 400)

        report = ReportRepository.get_by_uuid(db, report_uuid)
        if not report:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, ERROR_MESSAGES[ERROR_REPORT_NOT_FOUND], 404)

        if report.is_deleted:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, "Report has been deleted", 404)

        if not report.path:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, "Report file path not found", 404)

        # Use storage service to download file
        from app.services.storage.storage_factory import StorageFactory
        
        storage_service = StorageFactory.create_storage_service()
        
        # Download file from storage
        file_content = await storage_service.download_file(report.path)
        
        if not file_content:
            raise_http_exception(ERROR_REPORT_NOT_FOUND, "Failed to retrieve report file from storage", 404)
        
        # Generate filename based on report name and format
        filename = f"{report.name}.{report.format}"
        
        # Return file for download using StreamingResponse
        return StreamingResponse(
            iter([file_content]),
            media_type="application/octet-stream",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except HTTPException as e:
        raise e
    except Exception as e:
        raise_http_exception(ERROR_REPORT_GENERATION_FAILED, f"Failed to download report: {str(e)}", 500)

