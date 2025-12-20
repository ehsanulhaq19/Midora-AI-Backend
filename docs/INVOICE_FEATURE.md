# Invoice Feature Documentation

## Overview

The Invoice feature provides automated invoice generation for subscription purchases and renewals. Invoices are generated as HTML files and stored in the configured storage system (S3 or offline storage).

## Features

- Automatic invoice generation on subscription purchase
- Automatic invoice generation on subscription renewal
- Professional invoice template with company branding
- Storage integration (S3 or offline)
- Invoice retrieval API for users

## Models

### Invoice Model

The `Invoice` model stores invoice file information:

- `file_name`: Name of the invoice file
- `file_path`: Path to the invoice file in storage
- `storage_type`: Storage type ("s3" or "offline")
- `type`: Invoice type (default: "invoice")

### InvoiceSubscription Model

The `InvoiceSubscription` model links invoices to subscriptions and users:

- `invoice_id`: Foreign key to Invoice
- `subscription_id`: Foreign key to Subscription
- `user_id`: Foreign key to User

## API Endpoints

### Get User Subscription Invoices

**Endpoint:** `GET /api/v1/invoice-subscription`

**Authentication:** Required (Bearer token)

**Description:** Retrieves all invoices for the authenticated user's subscriptions.

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "uuid": "encoded_uuid",
      "file_name": "Invoice John Doe Premium January 2024.html",
      "file_path": "invoices/...",
      "storage_type": "s3",
      "type": "invoice",
      "subscription_id": 1,
      "subscription_uuid": "encoded_subscription_uuid",
      "plan_name": "Premium",
      "billing_cycle": "MONTHLY",
      "amount": 29.99,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

**Error Responses:**
- `401 Unauthorized`: Authentication required
- `404 Not Found`: No invoices found

## Invoice Generation

### Automatic Generation

Invoices are automatically generated when:
1. A user purchases a new subscription
2. A subscription is renewed (via webhook)

### Invoice File Naming

Invoice files are named using the format:
```
Invoice <user name> <plan name> <month> <year>.html
```

Example: `Invoice John Doe Premium January 2024.html`

### Invoice Template

The invoice template includes:
- Company logo and branding
- Invoice number and date
- User billing information
- Subscription details
- Payment information
- Itemized billing
- Total amount

## Storage Configuration

Invoices are stored based on the `FILE_STORAGE_TYPE` configuration:

- **S3**: Invoices are uploaded to AWS S3 bucket
- **Offline**: Invoices are stored in the local file system

The storage type is automatically determined from the configuration and stored with each invoice record.

## Service Layer

### InvoiceService

The `InvoiceService` handles:
- Invoice HTML generation from template
- File upload to storage
- Invoice and InvoiceSubscription record creation
- Invoice retrieval for users

### Key Methods

- `create_invoice_for_subscription()`: Creates an invoice for a subscription
- `get_user_invoices()`: Retrieves all invoices for a user

## Integration Points

### Subscription Checkout

Invoices are automatically created after successful subscription checkout in the `SubscriptionCheckoutService.start_subscription()` method.

### Subscription Renewal

Invoices should be created when subscription renewal webhooks are processed (to be implemented in webhook handlers).

## Error Handling

The following error types are used:
- `ERROR_INVOICE_NOT_FOUND`: Invoice not found
- `ERROR_INVOICE_CREATION_FAILED`: Failed to create invoice
- `ERROR_INVOICE_SUBSCRIPTION_NOT_FOUND`: Invoice subscription not found
- `ERROR_INVOICE_SUBSCRIPTION_CREATION_FAILED`: Failed to create invoice subscription
- `ERROR_FILE_STORAGE_ERROR`: File storage operation failed

## Database Schema

### invoices table
- `id`: Primary key
- `uuid`: Unique identifier
- `file_name`: Invoice file name
- `file_path`: Storage path
- `storage_type`: Storage type
- `type`: Invoice type
- `created_at`: Creation timestamp
- `updated_at`: Update timestamp

### invoice_subscriptions table
- `id`: Primary key
- `uuid`: Unique identifier
- `invoice_id`: Foreign key to invoices
- `subscription_id`: Foreign key to subscriptions
- `user_id`: Foreign key to users
- `created_at`: Creation timestamp
- `updated_at`: Update timestamp

## Future Enhancements

- PDF generation for invoices
- Email delivery of invoices
- Invoice download endpoint
- Invoice history pagination
- Invoice search and filtering

