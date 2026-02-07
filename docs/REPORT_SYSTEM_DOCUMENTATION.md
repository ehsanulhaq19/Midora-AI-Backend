# Report Generation System Documentation

## Overview

The Report Generation System is a comprehensive module designed to generate, manage, and store various business reports within the Midora.ai platform. It supports multiple report types and sub-types with flexible output formats including CSV, XLSX, DOCX, and PDF.

## Architecture

### System Components

1. **Report Model** (`app/models/report.py`)
   - Stores report metadata and status
   - Tracks report creation, format, and storage path
   - Supports soft deletion for data integrity

2. **Report Constants** (`app/constants/report_constants.py`)
   - Defines all available report types and sub-types
   - Provides validation utilities
   - Contains report type metadata and descriptions

3. **Report Repository** (`app/repositories/report_repository.py`)
   - Handles all database operations for reports
   - Implements pagination, filtering, and sorting
   - Manages soft and hard deletion

4. **Report Services** (`app/services/reports/`)
   - Base service for common functionality
   - Type-specific report services for data generation
   - Report generation orchestration service

5. **Report Routes** (`app/routes/v1/admin/report_routes.py`)
   - API endpoints for report management
   - Requires admin authentication
   - Handles validation and error responses

## Available Report Types

### 1. User Account Reports

Tracks user metrics and growth patterns.

**Sub-types:**
- `user_growth`: New, active, churned, and reactivated users
- `active_vs_inactive_users`: User segmentation by activity threshold
- `user_type_breakdown`: Classification by subscription status and plan

### 2. Subscription Revenue Reports

Revenue and subscription metrics.

**Sub-types:**
- `subscription_overview`: Active, new, renewed, cancelled subscriptions
- `revenue_report`: Aggregated payments and net revenue
- `mrr_arr`: Monthly and annual recurring revenue
- `payment_failures`: Failed, refunded, and chargeback events

### 3. AI Usage Reports

AI model consumption and usage patterns.

**Sub-types:**
- `overall_ai_usage`: Total prompts, completions, and tokens
- `model_wise_usage`: Requests and costs by model
- `user_wise_consumption`: Per-user usage and quotas
- `category_wise_usage`: Usage by query category

### 4. Cost & Profitability Reports

Financial analysis of AI usage costs.

**Sub-types:**
- `ai_cost_report`: Token cost aggregation
- `high_cost_users`: Users with high cost-to-revenue ratios

### 5. Growth & Product Reports

Product performance and retention metrics.

**Sub-types:**
- `conversion_funnel`: User progression from signup to paid
- `retention_analysis`: Cohort-based retention metrics

## API Endpoints

### Generate Report

**Endpoint:** `POST /api/v1/admin/reports/generate`

**Authentication:** Bearer token (Admin role required)

**Query Parameters:**
- `report_type` (required): Type of report
- `report_sub_type` (required): Sub-type of report
- `date_range_start` (required): Start date (YYYY-MM-DD)
- `date_range_end` (required): End date (YYYY-MM-DD)
- `format` (optional): Report format (csv, xlsx, docx, pdf) - default: pdf

**Response:**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid",
    "name": "report_name",
    "report_type": "user_account",
    "report_sub_type": "user_growth",
    "status": "success",
    "format": "pdf",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

**Error Responses:**
- `400`: Invalid parameters (report type, date range, format)
- `401`: Unauthorized (missing or invalid token)
- `500`: Report generation failed

### Get Reports List

**Endpoint:** `GET /api/v1/admin/reports/list`

**Authentication:** Bearer token (Admin role required)

**Query Parameters:**
- `skip` (optional): Records to skip (default: 0)
- `limit` (optional): Records to return (default: 10, max: 100)
- `sort_by` (optional): Sort field (created_at, name, status, created_by)
- `sort_order` (optional): asc or desc (default: desc)
- `report_type` (optional): Filter by type
- `report_sub_type` (optional): Filter by sub-type
- `status` (optional): Filter by status (success, error, pending)
- `created_by_encoded_uuid` (optional): Filter by creator
- `date_range_start` (optional): Filter by date (YYYY-MM-DD)
- `date_range_end` (optional): Filter by date (YYYY-MM-DD)

**Response:**
```json
{
  "success": true,
  "data": {
    "reports": [...],
    "total_count": 45,
    "skip": 0,
    "limit": 10
  }
}
```

### Get Report Details

**Endpoint:** `GET /api/v1/admin/reports/{report_encoded_uuid}`

**Authentication:** Bearer token (Admin role required)

**Response:**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid",
    "name": "report_name",
    "report_type": "user_account",
    "status": "success",
    "path": "/reports/2024/01/15/report_name.html",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

### Delete Report

**Endpoint:** `DELETE /api/v1/admin/reports/{report_encoded_uuid}`

**Authentication:** Bearer token (Admin role required)

**Response:**
```json
{
  "success": true,
  "data": {"message": "Report deleted successfully"}
}
```

### Get Available Report Types

**Endpoint:** `GET /api/v1/admin/reports/types/available`

**Authentication:** Bearer token (Admin role required)

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "type": "user_account",
      "sub_types": ["user_growth", "active_vs_inactive_users", "user_type_breakdown"]
    },
    ...
  ]
}
```

## HTML Report Template

Reports are generated with a professional HTML template that includes:

- **Header**: Logo, app name, report metadata
- **Summary Section**: Key metrics in card format
- **Data Tables**: Detailed breakdown by section
- **Professional Styling**: Responsive design, print-friendly
- **Footer**: Copyright and confidentiality notice

### Template Features

- Responsive grid layout
- Mobile-friendly design
- Print-optimized CSS
- Data visualization with tables
- Professional color scheme (Blue #007bff)

## Error Handling

### Error Types

- `REPORT_NOT_FOUND`: Report UUID not found
- `INVALID_REPORT_TYPE`: Report type doesn't exist
- `INVALID_REPORT_SUB_TYPE`: Report sub-type invalid for type
- `INVALID_DATE_RANGE`: Start date >= end date
- `INVALID_REPORT_FORMAT`: Format not in [csv, xlsx, docx, pdf]
- `REPORT_GENERATION_FAILED`: Internal generation error
- `REPORT_ACCESS_DENIED`: User lacks access permission

### HTTP Status Codes

- `400`: Bad request (invalid parameters)
- `401`: Unauthorized (missing/invalid token)
- `403`: Forbidden (access denied)
- `404`: Not found (report doesn't exist)
- `500`: Server error (generation failed)

## Report Model Fields

```python
Report(
    id: int                      # Auto-incrementing primary key
    uuid: str                    # Unique identifier
    name: str                    # Human-readable report name
    report_type: str             # Type of report
    report_sub_type: str         # Sub-type of report
    created_by: int              # User ID of creator
    format: ReportFormat         # Output format enum
    path: str                    # Storage file path
    is_deleted: bool             # Soft delete flag
    status: ReportStatus         # success, error, pending
    date_range_start: datetime   # Report period start
    date_range_end: datetime     # Report period end
    error_message: str           # Error details if failed
    metadata: dict               # Additional data
    created_at: datetime         # Creation timestamp
    updated_at: datetime         # Last update timestamp
)
```

## Service Layer Structure

### BaseReportService

Abstract base class providing common functionality:
- HTML generation with templating
- Logo encoding and handling
- Content formatting utilities

### Type-Specific Services

Each report type has a dedicated service:
- `UserGrowthReportService`: User metrics
- `SubscriptionRevenueReportService`: Revenue data
- `AiUsageReportService`: AI consumption

### ReportGenerationService

Orchestrates the complete workflow:
1. Validates parameters
2. Loads report service for type
3. Generates report data
4. Creates HTML content
5. Saves to storage
6. Creates database record

## Usage Examples

### Python Client

```python
from app.services.reports.report_generation_service import ReportGenerationService
from app.core.database import SessionLocal
from datetime import datetime, timedelta

db = SessionLocal()
service = ReportGenerationService(db)

end_date = datetime.now()
start_date = end_date - timedelta(days=30)

result = await service.generate_report(
    report_type="user_account",
    report_sub_type="user_growth",
    date_range_start=start_date,
    date_range_end=end_date,
    format="pdf",
    created_by_user_id=1
)

if result["success"]:
    print(f"Report generated: {result['report']['name']}")
    print(f"Path: {result['report']['path']}")
```

### cURL API Call

```bash
curl -X POST "http://api.example.com/api/v1/admin/reports/generate" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "report_type": "user_account",
    "report_sub_type": "user_growth",
    "date_range_start": "2024-01-01",
    "date_range_end": "2024-01-31",
    "format": "pdf"
  }'
```

## File Storage

Reports are stored with the following structure:

```
reports/
  └── YYYY/
      └── MM/
          └── DD/
              ├── report_name.html
              ├── report_name.csv
              ├── report_name.xlsx
              └── report_name.pdf
```

Support for both AWS S3 and local file storage through the storage factory pattern.

## Performance Considerations

- Reports are generated asynchronously
- Database queries are optimized with proper indexing
- Pagination prevents large result sets
- File storage is configurable per deployment

## Security

- Admin authentication required for all endpoints
- Report creator is tracked for audit purposes
- Soft deletion preserves historical data
- User isolation: Only admin can access all reports
- Input validation on all parameters

## Testing

### Unit Tests
- Service logic validation
- HTML generation
- Data transformation

### Feature Tests
- API endpoint functionality
- Authentication and authorization
- Error handling and response formats

Run tests:
```bash
pytest test/unit/test_report_services.py
pytest test/feature/test_report_api.py
```

## Future Enhancements

1. **Scheduled Reports**: Automatic periodic generation
2. **Report Templates**: Custom formatting
3. **Export Notifications**: Email delivery of reports
4. **Historical Comparison**: Year-over-year analysis
5. **Real-time Dashboards**: Live report updates
6. **Custom Filters**: User-defined report segments
7. **Data Visualization**: Charts and graphs
8. **Audit Trail**: Detailed access logging

## Troubleshooting

### Report Generation Fails

1. Check database connectivity
2. Verify date range validity
3. Ensure admin permissions
4. Check storage availability
5. Review error message in response

### Missing Data in Reports

1. Verify date range has sufficient data
2. Check user permissions for data access
3. Confirm report type and sub-type combination
4. Review data quality in source tables

### Storage Issues

1. Verify S3 credentials if using AWS
2. Check local file permissions
3. Ensure adequate disk space
4. Review storage configuration

