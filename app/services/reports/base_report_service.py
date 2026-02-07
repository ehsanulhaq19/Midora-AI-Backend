"""
Base report service providing common functionality for all report types.

This module contains base classes and utilities for report generation,
formatting, and file handling.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional, List
from jinja2 import Template
import base64


class BaseReportService(ABC):
    """
    Abstract base class for report generation services.
    
    All specific report services should inherit from this class and implement
    the required abstract methods.
    """

    def __init__(self):
        """
        Initialize the base report service.
        """
        pass

    @abstractmethod
    async def generate_report_data(self, date_range_start: datetime, date_range_end: datetime) -> Dict[str, Any]:
        """
        Generate the report data to be included in the report.
        
        This method must be implemented by subclasses to fetch and process data
        specific to the report type.
        
        Args:
            date_range_start (datetime): Start date for report data
            date_range_end (datetime): End date for report data
            
        Returns:
            Dict[str, Any]: Report data dictionary
        """
        pass

    def generate_html(
        self,
        report_name: str,
        report_type: str,
        report_sub_type: str,
        report_data: Dict[str, Any],
        logo_base64: Optional[str] = None
    ) -> str:
        """
        Generate HTML content for the report.
        
        Args:
            report_name (str): Name of the report
            report_type (str): Type of the report
            report_sub_type (str): Sub-type of the report
            report_data (Dict[str, Any]): Data to be included in the report
            logo_base64 (Optional[str]): Base64 encoded logo image
            
        Returns:
            str: HTML content as string
        """
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ report_name }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: #333;
            background-color: #f5f5f5;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 40px;
            border-bottom: 3px solid #007bff;
            padding-bottom: 20px;
        }
        
        .logo-section {
            flex: 1;
        }
        
        .logo {
            width: 60px;
            height: 60px;
            margin-bottom: 10px;
        }
        
        .app-name {
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
            margin-bottom: 5px;
        }
        
        .app-tagline {
            font-size: 12px;
            color: #666;
        }
        
        .report-info {
            flex: 1;
            text-align: right;
        }
        
        .report-title {
            font-size: 22px;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }
        
        .report-meta {
            font-size: 13px;
            color: #666;
            line-height: 1.6;
        }
        
        .report-meta-item {
            margin-bottom: 5px;
        }
        
        .generated-at {
            font-size: 12px;
            color: #999;
            margin-top: 10px;
        }
        
        .content {
            margin-bottom: 30px;
        }
        
        .section-title {
            font-size: 18px;
            font-weight: bold;
            color: #333;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #e0e0e0;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
            font-size: 13px;
        }
        
        th {
            background-color: #007bff;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }
        
        td {
            padding: 10px 12px;
            border-bottom: 1px solid #e0e0e0;
        }
        
        tr:nth-child(even) {
            background-color: #f9f9f9;
        }
        
        tr:hover {
            background-color: #f0f0f0;
        }
        
        .summary-section {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .summary-card {
            background-color: #f0f7ff;
            border-left: 4px solid #007bff;
            padding: 15px;
            border-radius: 4px;
        }
        
        .summary-label {
            font-size: 12px;
            color: #666;
            margin-bottom: 5px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .summary-value {
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
        }
        
        .footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #e0e0e0;
            text-align: center;
            color: #999;
            font-size: 12px;
        }
        
        .footer-text {
            margin-bottom: 5px;
        }
        
        .no-data {
            text-align: center;
            padding: 40px;
            color: #999;
            font-style: italic;
        }
        
        .chart-container {
            margin-bottom: 30px;
            text-align: center;
        }
        
        @media print {
            body {
                background-color: white;
                padding: 0;
            }
            
            .container {
                box-shadow: none;
                padding: 20px;
            }
            
            table {
                page-break-inside: avoid;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo-section">
                {% if logo %}
                <img src="{{ logo }}" alt="Midora AI Logo" class="logo">
                {% endif %}
                <div class="app-name">Midora AI</div>
                <div class="app-tagline">Advanced Analytics & Reporting</div>
            </div>
            <div class="report-info">
                <div class="report-meta">
                    <div class="report-meta-item"><strong>Type:</strong> {{ report_type_label }}</div>
                    <div class="report-meta-item"><strong>Sub Type:</strong> {{ report_sub_type_label }}</div>
                    <div class="report-meta-item"><strong>Period:</strong> {{ date_range_start }} to {{ date_range_end }}</div>
                </div>
                <div class="generated-at">Generated on {{ generated_at }}</div>
            </div>
        </div>
        
        <div class="content">
            {{ content_html }}
        </div>
        
        <div class="footer">
            <div class="footer-text">© {{ current_year }} Midora AI. All rights reserved.</div>
            <div class="footer-text">Confidential - For authorized users only</div>
        </div>
    </div>
</body>
</html>
        """

        template = Template(html_template)
        html_content = template.render(
            report_name=report_name,
            report_type_label=self._format_label(report_type),
            report_sub_type_label=self._format_label(report_sub_type),
            date_range_start=report_data.get("date_range_start", ""),
            date_range_end=report_data.get("date_range_end", ""),
            generated_at=datetime.now().strftime("%B %d, %Y at %I:%M %p"),
            current_year=datetime.now().year,
            logo=logo_base64,
            content_html=self._generate_content_html(report_data)
        )

        return html_content

    def _format_label(self, text: str) -> str:
        """
        Convert underscore-separated text to title case.
        
        Args:
            text (str): Text to format
            
        Returns:
            str: Formatted text
        """
        return text.replace("_", " ").title()

    def _generate_content_html(self, report_data: Dict[str, Any]) -> str:
        """
        Generate HTML content for report data.
        
        This method can be overridden by subclasses for custom content generation.
        
        Args:
            report_data (Dict[str, Any]): Report data
            
        Returns:
            str: HTML content
        """
        content = ""

        if "summary" in report_data:
            content += self._generate_summary_html(report_data["summary"])

        if "tables" in report_data:
            for table_data in report_data["tables"]:
                content += self._generate_table_html(table_data)

        return content if content else '<div class="no-data">No data available for this report.</div>'

    def _generate_summary_html(self, summary: Dict[str, Any]) -> str:
        """
        Generate HTML for summary statistics.
        
        Args:
            summary (Dict[str, Any]): Summary data
            
        Returns:
            str: HTML content
        """
        html = '<div class="summary-section">'

        for key, value in summary.items():
            html += f"""
            <div class="summary-card">
                <div class="summary-label">{self._format_label(key)}</div>
                <div class="summary-value">{value}</div>
            </div>
            """

        html += '</div>'
        return html

    def _generate_table_html(self, table_data: Dict[str, Any]) -> str:
        """
        Generate HTML table from data.
        
        Args:
            table_data (Dict[str, Any]): Table data with 'title', 'headers', and 'rows'
            
        Returns:
            str: HTML table
        """
        title = table_data.get("title", "")
        headers = table_data.get("headers", [])
        rows = table_data.get("rows", [])

        html = f'<div class="section-title">{title}</div>'

        if not rows:
            html += '<div class="no-data">No data available for this section.</div>'
            return html

        html += '<table><thead><tr>'

        for header in headers:
            html += f'<th>{header}</th>'

        html += '</tr></thead><tbody>'

        for row in rows:
            html += '<tr>'
            for cell in row:
                html += f'<td>{cell}</td>'
            html += '</tr>'

        html += '</tbody></table>'

        return html

    @staticmethod
    def encode_logo_to_base64(logo_path: str) -> Optional[str]:
        """
        Encode an image file to base64 data URI.
        
        Args:
            logo_path (str): Path to the logo file
            
        Returns:
            Optional[str]: Data URI string or None if file not found
        """
        try:
            with open(logo_path, "rb") as img_file:
                img_data = base64.b64encode(img_file.read()).decode("utf-8")
                return f"data:image/svg+xml;base64,{img_data}"
        except (FileNotFoundError, IOError):
            return None

