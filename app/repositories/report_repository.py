"""
Report repository for database operations related to reports.

This module handles all database operations for report entities following
the repository pattern.
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from app.models import Report, ReportStatus
from datetime import datetime


class ReportRepository:
    """
    Repository for Report model database operations.
    """

    @staticmethod
    def create(db: Session, report_data: dict) -> Report:
        """
        Create a new report record.
        
        Args:
            db (Session): Database session
            report_data (dict): Report data dictionary
            
        Returns:
            Report: Created report instance
        """
        report = Report(**report_data)
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def get_by_uuid(db: Session, uuid: str) -> Report:
        """
        Get report by UUID.
        
        Args:
            db (Session): Database session
            uuid (str): Report UUID
            
        Returns:
            Report: Report instance or None
        """
        return db.query(Report).filter(Report.uuid == uuid).first()

    @staticmethod
    def get_by_id(db: Session, report_id: int) -> Report:
        """
        Get report by ID.
        
        Args:
            db (Session): Database session
            report_id (int): Report ID
            
        Returns:
            Report: Report instance or None
        """
        return db.query(Report).filter(Report.id == report_id).first()

    @staticmethod
    def get_all(
        db: Session,
        skip: int = 0,
        limit: int = 10,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        report_type: str = None,
        report_sub_type: str = None,
        status: str = None,
        created_by: int = None,
        date_range_start: datetime = None,
        date_range_end: datetime = None,
        exclude_deleted: bool = True
    ):
        """
        Get all reports with optional filtering and sorting.
        
        Args:
            db (Session): Database session
            skip (int): Number of records to skip
            limit (int): Number of records to return
            sort_by (str): Field to sort by
            sort_order (str): Sort order (asc or desc)
            report_type (str): Filter by report type
            report_sub_type (str): Filter by report sub-type
            status (str): Filter by status
            created_by (int): Filter by creator user ID
            date_range_start (datetime): Filter by date range start
            date_range_end (datetime): Filter by date range end
            exclude_deleted (bool): Exclude soft deleted reports
            
        Returns:
            tuple: (total_count, reports)
        """
        query = db.query(Report)

        if exclude_deleted:
            query = query.filter(Report.is_deleted == False)

        if report_type:
            query = query.filter(Report.report_type == report_type)

        if report_sub_type:
            query = query.filter(Report.report_sub_type == report_sub_type)

        if status:
            query = query.filter(Report.status == status)

        if created_by:
            query = query.filter(Report.created_by == created_by)

        if date_range_start:
            query = query.filter(Report.created_at >= date_range_start)

        if date_range_end:
            query = query.filter(Report.created_at <= date_range_end)

        total_count = query.count()

        if sort_order.lower() == "asc":
            query = query.order_by(asc(getattr(Report, sort_by)))
        else:
            query = query.order_by(desc(getattr(Report, sort_by)))

        reports = query.offset(skip).limit(limit).all()

        return total_count, reports

    @staticmethod
    def update(db: Session, report: Report, update_data: dict) -> Report:
        """
        Update an existing report.
        
        Args:
            db (Session): Database session
            report (Report): Report instance to update
            update_data (dict): Dictionary with fields to update
            
        Returns:
            Report: Updated report instance
        """
        for key, value in update_data.items():
            if hasattr(report, key):
                setattr(report, key, value)

        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def soft_delete(db: Session, report: Report) -> Report:
        """
        Soft delete a report (mark as deleted without removing from database).
        
        Args:
            db (Session): Database session
            report (Report): Report instance to delete
            
        Returns:
            Report: Updated report instance
        """
        report.is_deleted = True
        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def delete(db: Session, report: Report):
        """
        Permanently delete a report from database.
        
        Args:
            db (Session): Database session
            report (Report): Report instance to delete
        """
        db.delete(report)
        db.commit()

    @staticmethod
    def get_recent_by_user_and_type(
        db: Session,
        user_id: int,
        report_type: str,
        report_sub_type: str,
        limit: int = 5
    ):
        """
        Get recent reports for a user by type and sub-type.
        
        Args:
            db (Session): Database session
            user_id (int): User ID
            report_type (str): Report type
            report_sub_type (str): Report sub-type
            limit (int): Maximum number of reports
            
        Returns:
            list: List of report instances
        """
        return db.query(Report).filter(
            and_(
                Report.created_by == user_id,
                Report.report_type == report_type,
                Report.report_sub_type == report_sub_type,
                Report.is_deleted == False
            )
        ).order_by(desc(Report.created_at)).limit(limit).all()

