# Cron Jobs Architecture

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ADMIN USER (Web Browser)                             │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │
                    ┌──────────────▼──────────────┐
                    │  Dashboard Navigation       │
                    │  /dashboard/cron-jobs      │
                    └──────────────┬──────────────┘
                                   │
          ┌────────────────────────▼────────────────────────────┐
          │         Frontend - React Component                  │
          │  (test-app/src/pages/CronJobs.tsx)                 │
          │                                                      │
          │  ┌────────────────────────────────────────┐        │
          │  │  Trigger Button                        │        │
          │  │  Loading State                         │        │
          │  │  Success/Error Messages                │        │
          │  │  Execution Logs                        │        │
          │  │  Info Section                          │        │
          │  └────────────────────────────────────────┘        │
          │                      │                              │
          └──────────────────────┼──────────────────────────────┘
                                 │
                     ┌───────────▼───────────┐
                     │  API Client           │
                     │  (cron-jobs.ts)       │
                     │  triggerCronJobs()    │
                     └───────────┬───────────┘
                                 │
                      ┌──────────▼──────────┐
                      │  HTTP POST Request   │
                      │  Authorization:      │
                      │  Bearer {jwt_token}  │
                      │  /api/v1/admin/      │
                      │  trigger-cron-jobs   │
                      └──────────┬──────────┘
                                 │
                   ╔═════════════╩════════════════╗
                   ║   BACKEND API SERVER         ║
                   ║   (FastAPI)                  ║
                   ║                              ║
                   ║   ┌──────────────────────┐  ║
                   ║   │ Route Handler        │  ║
                   ║   │ (app_routes.py)      │  ║
                   ║   │                      │  ║
                   ║   │ @router.post()       │  ║
                   ║   │ trigger_cron_jobs()  │  ║
                   ║   └──────────┬───────────┘  ║
                   ║              │               ║
                   ║   ┌──────────▼───────────┐  ║
                   ║   │ Auth Service         │  ║
                   ║   │                      │  ║
                   ║   │ • Validate JWT       │  ║
                   ║   │ • Check Admin Role   │  ║
                   ║   │ • Return User Info   │  ║
                   ║   └──────────┬───────────┘  ║
                   ║              │               ║
                   ║              ▼               ║
                   ║    Admin Access Valid?       ║
                   ║              │               ║
                   ║    ┌─────────┴─────────┐    ║
                   ║    │                   │     ║
                   ║    ▼ (Yes)         (No) ▼    ║
                   ║  Continue          403 Error ║
                   ║    │                   │     ║
                   ║    └─────────┬─────────┘    ║
                   ║              │               ║
                   ║   ┌──────────▼───────────┐  ║
                   ║   │ Cron Jobs Runner    │  ║
                   ║   │                      │  ║
                   ║   │ run_all_cron_jobs()  │  ║
                   ║   └──────────┬───────────┘  ║
                   ║              │               ║
              ┌────┴────────────────┼────────────────────┐
              │                     │                    │
              ▼                     ▼                    ▼
         Job 1                 Job 2                Job 3...
    ┌──────────────────┐  ┌──────────────────┐
    │ Subscription     │  │ Subscription     │
    │ Payment          │  │ Past Due         │
    │ Reminders        │  │ Updater          │
    │ (Send Emails)    │  │ (Update Status)  │
    └──────────────────┘  └──────────────────┘
              │                     │
              └─────────────────────┼─────────────────────┘
                                    │
                   ┌────────────────▼────────────────┐
                   │      Database                   │
                   │  • Subscriptions                │
                   │  • Users                        │
                   │  • Email Logs                   │
                   │  • Updates                      │
                   └────────────────┬────────────────┘
                                    │
                        ┌───────────▼──────────┐
                        │  Response Handler    │
                        │  • Compile Results   │
                        │  • Error Status      │
                        │  • Logging           │
                        └───────────┬──────────┘
                                    │
                      ┌─────────────▼─────────────┐
                      │  Success Response (200)    │
                      │  {                         │
                      │    "success": true,        │
                      │    "data": {               │
                      │      "message": "..."      │
                      │    }                       │
                      │  }                         │
                      └─────────────┬─────────────┘
                                    │
                   ╚════════════════╩════════════════╝
                                    │
                    ┌───────────────▼────────────────┐
                    │  Frontend Response Handler      │
                    │  • Parse Response              │
                    │  • Update UI State             │
                    │  • Display Success Message     │
                    │  • Add to Logs History         │
                    └───────────────┬────────────────┘
                                    │
                    ┌───────────────▼────────────────┐
                    │  Display to User               │
                    │  • Success Message             │
                    │  • Execution Log Entry         │
                    │  • Timestamp                   │
                    │  • Clear Button                │
                    └────────────────────────────────┘
```

## Component Interaction Flow

### Success Path

```
User Clicks Trigger Button
         ↓
API Call with JWT Token
         ↓
Backend Validation
    ├─ Token Valid? ✓
    └─ Admin Role? ✓
         ↓
Execute All Jobs
    ├─ Job 1: Success ✓
    ├─ Job 2: Success ✓
    ├─ Job 3: Success ✓
    └─ ... etc
         ↓
Compile Success Response
         ↓
Return 200 OK with Message
         ↓
Frontend Shows Success
         ↓
Add Entry to Execution Logs
```

### Error Path

```
User Clicks Trigger Button
         ↓
API Call with JWT Token
         ↓
Backend Validation
    ├─ Token Valid? ✓
    └─ Admin Role? ✗ (No)
         ↓
Return 403 Forbidden
         ↓
Error Response
    {
      "success": false,
      "error_type": "ADMIN_ACCESS_REQUIRED",
      "error_message": "..."
    }
         ↓
Frontend Shows Error Message
         ↓
Add Entry to Execution Logs
```

## Data Flow Diagram

```
┌────────────────────────────────────────────────────┐
│         Frontend State Management                  │
│                                                    │
│  isLoading: boolean                               │
│  executionLogs: ExecutionLog[]                    │
│  error: string | null                            │
│  success: string | null                          │
└────────────┬─────────────────────────────────────┘
             │
             │ (Action: triggerCronJobs)
             │
      ┌──────▼──────┐
      │  API Call   │
      │  Request    │
      └──────┬──────┘
             │
      ┌──────▼──────────────────┐
      │  Backend Processing     │
      │  • Auth Validation      │
      │  • Job Execution        │
      │  • Result Compilation   │
      └──────┬──────────────────┘
             │
      ┌──────▼──────────────────┐
      │  Response              │
      │  • Status Code         │
      │  • Data/Error          │
      │  • Error ID            │
      └──────┬──────────────────┘
             │
      ┌──────▼──────────────────┐
      │  State Update          │
      │  • Update isLoading    │
      │  • Add Log Entry       │
      │  • Set error/success   │
      └──────┬──────────────────┘
             │
      ┌──────▼──────────────────┐
      │  Re-render UI          │
      │  • Show message        │
      │  • Update logs         │
      │  • Enable/disable btn  │
      └──────────────────────────┘
```

## API Request/Response Cycle

```
┌─────────────────────────────────────────────────────────────────┐
│                     HTTP Request                                │
│                                                                 │
│  POST /api/v1/admin/trigger-cron-jobs HTTP/1.1                │
│  Host: api.example.com                                         │
│  Authorization: Bearer eyJhbGciOiJIUzI1NiI...                │
│  Content-Type: application/json                               │
│  Content-Length: 2                                             │
│                                                                 │
│  {}                                                            │
└─────────────────────────────────────────────────────────────────┘
                            ↓
                  [Backend Processing]
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                    HTTP Response                                │
│                                                                 │
│  HTTP/1.1 200 OK                                               │
│  Content-Type: application/json                               │
│  Content-Length: 87                                            │
│                                                                 │
│  {                                                             │
│    "success": true,                                           │
│    "data": {                                                  │
│      "message": "All cron jobs have been triggered             │
│                   successfully."                               │
│    }                                                           │
│  }                                                             │
└─────────────────────────────────────────────────────────────────┘
```

## Class Diagram

```
┌──────────────────────────────────┐
│    CronJobsApi (TypeScript)       │
├──────────────────────────────────┤
│ + triggerCronJobs()              │
│   : Promise<ApiResponse>         │
└──────────────────────────────────┘
           │
           │ implements
           ▼
┌──────────────────────────────────┐
│    API Client Interface          │
├──────────────────────────────────┤
│ + post<T>(url, data)             │
│ + get<T>(url)                    │
│ + put<T>(url, data)              │
│ + delete<T>(url)                 │
└──────────────────────────────────┘

┌──────────────────────────────────┐
│   AuthService (Python)           │
├──────────────────────────────────┤
│ + require_admin_access()         │
│ + authenticate_and_authorize()   │
│ + verify_token()                 │
└──────────────────────────────────┘

┌──────────────────────────────────┐
│   CronJobsRunner (Python)        │
├──────────────────────────────────┤
│ + run_all_cron_jobs()            │
│   - payment_reminders()          │
│   - past_due_updater()           │
│   - overdue_reminders()          │
│   - future_complete_finalizer()  │
│   - websocket_message_sender()   │
└──────────────────────────────────┘
```

## Module Dependencies

```
Frontend Dependencies:
├── React
├── React Router DOM
├── Axios (HTTP Client)
├── Tailwind CSS (Styling)
└── TypeScript

Backend Dependencies:
├── FastAPI
├── SQLAlchemy
├── JWT (python-jose)
├── Pydantic
├── Python Logger
└── SQLAlchemy ORM
```

## Error Handling Flow

```
Try to Execute
       │
       ├─ Auth Service Error
       │        │
       │        ▼
       │   400 Bad Request
       │
       ├─ Invalid Token
       │        │
       │        ▼
       │   401 Unauthorized
       │
       ├─ Insufficient Permissions
       │        │
       │        ▼
       │   403 Forbidden
       │
       ├─ Job Execution Error
       │        │
       │        ▼
       │   500 Internal Server Error
       │
       └─ All Checks Pass
                │
                ▼
           Execute Jobs
                │
                ▼
           Return 200 Success
```

## Database Interaction

```
Backend Route Handler
         │
         ▼
    Create DB Session
         │
         ▼
    AuthService(db)
         │
         ├─ Query User by Token
         │  └─ UserRepository
         │      └─ SELECT * FROM users
         │
         └─ Check User Roles
            └─ RoleRepository
               └─ SELECT * FROM user_roles
                     JOIN roles
         │
         ▼
    Execute Cron Jobs
         │
         ├─ Job 1
         │  └─ Database Operations
         │     ├─ SELECT subscriptions
         │     └─ INSERT/UPDATE logs
         │
         ├─ Job 2
         │  └─ Database Operations
         │     ├─ UPDATE subscriptions
         │     └─ INSERT history
         │
         └─ ... etc
         │
         ▼
    Commit & Close Session
         │
         ▼
    Return Response
```

## Deployment Architecture

```
┌─────────────────────┐
│   Production        │
│   Environment       │
│                     │
│  ┌───────────────┐  │
│  │  React App    │  │
│  │  (npm build)  │  │
│  └────────┬──────┘  │
│           │         │
│  ┌────────▼──────┐  │
│  │  Web Server   │  │
│  │  (nginx/node) │  │
│  └────────┬──────┘  │
└───────────┼─────────┘
            │
            │ API Calls
            │
┌───────────▼─────────┐
│  API Server         │
│  (FastAPI)          │
│                     │
│  ┌───────────────┐  │
│  │  Uvicorn      │  │
│  │  Gunicorn     │  │
│  └────────┬──────┘  │
│           │         │
│  ┌────────▼──────┐  │
│  │  Database     │  │
│  │  (PostgreSQL) │  │
│  └───────────────┘  │
└─────────────────────┘
```

---

**This diagram provides a visual representation of the complete Cron Jobs system architecture, data flow, and interactions.**

