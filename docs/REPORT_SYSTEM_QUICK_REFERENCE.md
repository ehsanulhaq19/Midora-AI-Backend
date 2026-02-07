# Report System - Quick Reference Guide

## 📋 What's Included

### Backend Components
- **Report Model** - Database entity for storing report metadata
- **Report Repository** - Data access layer with filtering and sorting
- **Report Services** - Business logic for report generation
- **API Routes** - REST endpoints for report management
- **Error Handling** - Comprehensive error codes and messages

### Frontend Components
- **Reports Page** - Full-featured report management UI
- **Report API Client** - Type-safe API integration
- **Navigation** - Integrated into admin dashboard

### Documentation
- **API Documentation** - Endpoint reference and examples
- **Implementation Summary** - Overview of all components
- **This Quick Reference** - Fast lookup guide

---

## 🚀 Getting Started

### 1. Access Reports Management
Navigate to: `Dashboard → Reports`

### 2. Generate a Report
```
1. Select Report Type (e.g., "User Account")
2. Select Sub-Type (e.g., "User Growth")
3. Choose Date Range
4. Select Format (PDF, CSV, XLSX, DOCX)
5. Click "Generate Report"
```

### 3. View Reports
- Table shows all generated reports
- Filter by type, status, or date range
- Sort by creation date, name, or status
- Paginate through results

### 4. Delete Report
- Click "Delete" button on any report
- Confirm deletion in modal

---

## 📊 Available Report Types

### User Account Reports
- `user_growth` - New, active users over time
- `active_vs_inactive_users` - User segmentation by activity
- `user_type_breakdown` - User classification by subscription

### Subscription Revenue Reports
- `subscription_overview` - Subscription metrics
- `revenue_report` - Payment and revenue aggregation
- `mrr_arr` - Monthly/annual recurring revenue
- `payment_failures` - Failed and refunded payments

### AI Usage Reports
- `overall_ai_usage` - Token and request totals
- `model_wise_usage` - Usage by AI model
- `user_wise_consumption` - Per-user consumption
- `category_wise_usage` - Usage by query category

### Cost & Profitability Reports
- `ai_cost_report` - Cost aggregation
- `high_cost_users` - High-cost user analysis

### Growth & Product Reports
- `conversion_funnel` - Signup to paid progression
- `retention_analysis` - Cohort retention metrics

---

## 🔗 API Endpoints

### Generate Report
```
POST /api/v1/admin/reports/generate
Query params:
  - report_type (required)
  - report_sub_type (required)
  - date_range_start (required) - YYYY-MM-DD
  - date_range_end (required) - YYYY-MM-DD
  - format (optional) - pdf|csv|xlsx|docx
```

### Get Reports
```
GET /api/v1/admin/reports/list
Query params:
  - skip (default: 0)
  - limit (default: 10, max: 100)
  - sort_by - created_at|name|status|created_by
  - sort_order - asc|desc
  - report_type (optional)
  - status (optional) - success|error|pending
  - date_range_start (optional)
  - date_range_end (optional)
```

### Get Report
```
GET /api/v1/admin/reports/{report_encoded_uuid}
```

### Delete Report
```
DELETE /api/v1/admin/reports/{report_encoded_uuid}
```

### Get Report Types
```
GET /api/v1/admin/reports/types/available
```

---

## ✅ Report Status

- **pending** - Report being generated
- **success** - Report generated successfully
- **error** - Report generation failed

---

## 📁 Output Formats

- **PDF** - Professional document format
- **CSV** - Spreadsheet compatible
- **XLSX** - Excel format with formatting
- **DOCX** - Word document format
- **HTML** - Web-ready format

---

## 🔐 Authentication

All API endpoints require:
```
Header: Authorization: Bearer <admin_token>
```

Only admin users can access report endpoints.

---

## 📝 Report Files

Files are stored in:
```
reports/
  └── YYYY/MM/DD/
      ├── report_name.html
      ├── report_name.csv
      ├── report_name.xlsx
      └── report_name.pdf
```

---

## 🛠️ Common Tasks

### Generate Monthly User Growth Report
```
Type: user_account
Sub-Type: user_growth
Start: 2024-01-01
End: 2024-01-31
Format: pdf
```

### Filter Reports by Status
```
Sort by: created_at
Status: success
```

### Find Reports by Creator
```
Created by: [user_uuid]
```

### View Recent Reports
```
Sort by: created_at
Sort order: desc
Limit: 10
```

---

## ⚠️ Error Messages

| Error | Meaning | Solution |
|-------|---------|----------|
| Invalid report type | Report type doesn't exist | Select from available types |
| Invalid date range | Start >= End date | Ensure start < end |
| REPORT_NOT_FOUND | Report UUID not found | Check UUID is correct |
| REPORT_GENERATION_FAILED | Internal error | Check logs or try again |
| Unauthorized | Missing token or expired | Login again |

---

## 📊 Report Data Included

### User Growth Report
- New users count
- Active users count
- Verified users count
- Daily statistics table

### Revenue Report
- Active subscriptions
- New subscriptions
- Cancelled subscriptions
- Total revenue
- Revenue by plan

### AI Usage Report
- Total queries
- Input/output tokens
- Total cost
- Model-wise breakdown
- Top users by usage

---

## 🔍 Filtering Tips

1. **Date Range Filtering**
   - Use YYYY-MM-DD format
   - Start date must be before end date
   - Leave empty to show all reports

2. **Status Filtering**
   - `success` - Completed reports
   - `error` - Failed reports
   - `pending` - In progress reports

3. **Report Type Filtering**
   - Select type to show only that type
   - Combine with sub-type for more specific filtering

---

## 📈 Performance Notes

- Reports with large date ranges may take longer
- Pagination limit of 100 records per page
- Multiple filters improve query performance
- Recent reports load faster

---

## 🔄 Refresh Data

Reports do not auto-refresh. To see latest:
1. Filter or sort the table
2. Page through results
3. Generate a new report

---

## 💾 Storage Requirements

- PDF reports: ~50-200 KB average
- CSV reports: ~10-50 KB average
- XLSX reports: ~20-100 KB average
- DOCX reports: ~15-75 KB average

Ensure adequate storage space on configured storage backend.

---

## 📞 Support

For issues:
1. Check REPORT_SYSTEM_DOCUMENTATION.md
2. Review error messages in API response
3. Check application logs
4. Contact system administrator

---

## 🎓 Learning Path

1. Start with User Growth reports (simplest)
2. Explore Revenue reports (financial focus)
3. Try AI Usage reports (technical depth)
4. Analyze Cost reports (profitability)
5. Review Growth reports (product metrics)

---

## ⚡ Quick Commands

### Via API (Python)
```python
from app.services.reports.report_generation_service import ReportGenerationService
from datetime import datetime, timedelta

service = ReportGenerationService(db)
result = await service.generate_report(
    report_type="user_account",
    report_sub_type="user_growth",
    date_range_start=datetime(2024, 1, 1),
    date_range_end=datetime(2024, 1, 31),
    format="pdf",
    created_by_user_id=1
)
```

### Via cURL
```bash
curl -X GET \
  "http://api.example.com/api/v1/admin/reports/list?skip=0&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 📚 Related Documentation

- `REPORT_SYSTEM_DOCUMENTATION.md` - Full documentation
- `REPORT_SYSTEM_IMPLEMENTATION_SUMMARY.md` - Implementation details
- API tests: `test/feature/test_report_api.py`
- Service tests: `test/unit/test_report_services.py`

---

Last Updated: 2024-01-15
Version: 1.0.0

