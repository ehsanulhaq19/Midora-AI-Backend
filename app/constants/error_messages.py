"""
Error Messages Constants
Contains all error message definitions used throughout the application
Provides centralized error message management and consistent error responses
"""

from .error_types import *

# Default error messages for each error type
ERROR_MESSAGES = {
    ERROR_UNAUTHENTICATED: "Authentication required. Please log in to continue.",
    ERROR_UNAUTHORIZED: "You are not authorized to perform this action.",
    ERROR_INVALID_TOKEN: "Invalid or malformed authentication token.",
    ERROR_TOKEN_EXPIRED: "Authentication token has expired. Please log in again.",
    ERROR_INVALID_CREDENTIALS: "Incorrect email or password.",
    ERROR_ACCOUNT_DISABLED: "Your account has been disabled. Please contact support.",
    ERROR_ACCOUNT_LOCKED: "Your account has been locked due to multiple failed login attempts.",
    
    ERROR_NOT_VERIFIED_USER: "Please verify your email before accessing this feature.",
    ERROR_EMAIL_ALREADY_REGISTERED: "An account with this email address already exists.",
    ERROR_USER_NOT_FOUND: "User not found.",
    ERROR_INVALID_OTP: "Invalid or expired OTP code.",
    ERROR_OTP_EXPIRED: "OTP code has expired. Please request a new one.",
    ERROR_OTP_ALREADY_VERIFIED: "This OTP has already been used for verification.",
    ERROR_EMAIL_VERIFICATION_REQUIRED: "Email verification is required to access this feature.",
    ERROR_EMAIL_NOT_FOUND: "No account found with this email address.",
    ERROR_PASSWORD_RESET_FAILED: "Password reset failed. Please try again.",
    ERROR_INVALID_PASSWORD_RESET_TOKEN: "Invalid or expired password reset token.",
    ERROR_INVALID_INPUT: "Invalid input provided.",
    ERROR_MISSING_REQUIRED_FIELD: "Required field is missing.",
    ERROR_INVALID_EMAIL_FORMAT: "Invalid email format.",
    ERROR_INVALID_PASSWORD_FORMAT: "Password does not meet requirements.",
    ERROR_PASSWORD_TOO_WEAK: "Password is too weak. Please choose a stronger password.",
    ERROR_INVALID_USERNAME_FORMAT: "Invalid username format.",
    ERROR_QUERY_TOO_LONG: "Query is too long. Please shorten your request.",
    ERROR_INVALID_MODEL: "The selected model is not available or invalid.",
    ERROR_INVALID_UUID: "Invalid UUID provided.",
    ERROR_INVALID_ENCODED_UUID: "Invalid encoded UUID provided.",
    ERROR_INVALID_ENCODED_USER_ID: "Invalid encoded user ID provided.",
    
    ERROR_PLAN_LIMIT_EXCEEDED: "You have exceeded your monthly plan limit. Please upgrade your plan.",
    ERROR_DAILY_QUOTA_EXCEEDED: "You have exceeded your daily quota. Please try again tomorrow.",
    ERROR_MONTHLY_QUOTA_EXCEEDED: "You have exceeded your monthly quota. Please upgrade your plan.",
    ERROR_INSUFFICIENT_TOKENS: "The query is too long for the selected model.",
    ERROR_UNETHICAL_QUERY: "This query appears to be unethical or inappropriate. Please rephrase your request.",
    ERROR_CONTENT_GENERATION_FAILED: "Failed to generate content. Please try again.",
    ERROR_COST_ESTIMATION_FAILED: "Failed to estimate cost. Please try again.",
    ERROR_QUERY_CATEGORIZATION_FAILED: "Failed to categorize query. Please try again.",
    
    ERROR_AI_SERVICE_UNAVAILABLE: "AI service is currently unavailable. Please try again later.",
    ERROR_AI_PROVIDER_ERROR: "An error occurred with the AI provider. Please try again.",
    ERROR_AI_MODEL_NOT_AVAILABLE: "The requested AI model is not available.",
    ERROR_AI_RATE_LIMIT_EXCEEDED: "AI service rate limit exceeded. Please try again later.",
    ERROR_AI_API_KEY_INVALID: "Invalid AI service API key.",
    ERROR_AI_API_QUOTA_EXCEEDED: "AI service quota exceeded. Please try again later.",
    ERROR_AI_API_KEY_NOT_CONFIGURED: "AI service API key not configured.",
    ERROR_EMPTY_QUERY_PROVIDED: "Empty query provided.",
    ERROR_AI_REQUEST_FAILED: "AI service request failed. Please try again.",
    ERROR_AI_RESPONSE_PARSE_FAILED: "Failed to parse AI service response. Please try again.",
    ERROR_AI_NO_RESPONSE_GENERATED: "No response generated from AI service. Please try again.",
    
    ERROR_EMAIL_SEND_FAILED: "Failed to send email. Please try again.",
    ERROR_EMAIL_SERVICE_UNAVAILABLE: "Email service is currently unavailable.",
    ERROR_INVALID_EMAIL_ADDRESS: "Invalid email address provided.",
    ERROR_EMAIL_TEMPLATE_NOT_FOUND: "Email template not found.",
    
    ERROR_DATABASE_CONNECTION_FAILED: "Database connection failed. Please try again later.",
    ERROR_DATABASE_QUERY_FAILED: "Database query failed. Please try again.",
    ERROR_REDIS_CONNECTION_FAILED: "Cache service connection failed. Please try again later.",
    ERROR_REDIS_OPERATION_FAILED: "Cache operation failed. Please try again.",
    ERROR_REDIS_SET_FAILED: "Failed to store data in cache. Please try again.",
    ERROR_REDIS_GET_FAILED: "Failed to retrieve data from cache. Please try again.",
    ERROR_REDIS_DELETE_FAILED: "Failed to delete data from cache. Please try again.",
    ERROR_REDIS_EXISTS_FAILED: "Failed to check data existence in cache. Please try again.",
    ERROR_REDIS_EXPIRE_FAILED: "Failed to set expiration for cached data. Please try again.",
    ERROR_REDIS_TTL_FAILED: "Failed to get expiration time for cached data. Please try again.",
    ERROR_REDIS_KEYS_FAILED: "Failed to retrieve keys from cache. Please try again.",
    ERROR_REDIS_FLUSH_FAILED: "Failed to clear cache. Please try again.",
    ERROR_REDIS_PING_FAILED: "Cache service is not responding. Please try again later.",
    ERROR_FILE_UPLOAD_FAILED: "File upload failed. Please try again.",
    ERROR_FILE_NOT_FOUND: "File not found.",
    ERROR_FILE_TOO_LARGE: "File size exceeds the maximum allowed limit.",
    
    ERROR_INTERNAL_SERVER_ERROR: "An internal server error occurred. Please try again later.",
    ERROR_SERVICE_UNAVAILABLE: "Service is temporarily unavailable. Please try again later.",
    ERROR_GATEWAY_TIMEOUT: "Request timeout. Please try again.",
    ERROR_REQUEST_TIMEOUT: "Request timed out. Please try again.",
    ERROR_TOO_MANY_REQUESTS: "Too many requests. Please try again later.",
    ERROR_MAINTENANCE_MODE: "Service is under maintenance. Please try again later.",
    
    ERROR_SUBSCRIPTION_EXPIRED: "Your subscription has expired. Please renew to continue.",
    ERROR_SUBSCRIPTION_NOT_FOUND: "Subscription not found.",
    ERROR_PAYMENT_FAILED: "Payment failed. Please try again or contact support.",
    ERROR_PAYMENT_METHOD_INVALID: "Invalid payment method.",
    ERROR_BILLING_CYCLE_ERROR: "Billing cycle error. Please contact support.",
    
    ERROR_FEATURE_NOT_AVAILABLE: "This feature is not available in your current plan.",
    ERROR_PERMISSION_DENIED: "Permission denied for this action.",
    ERROR_ROLE_INSUFFICIENT: "Your role does not have sufficient permissions for this action.",
    ERROR_ACCESS_RESTRICTED: "Access to this resource is restricted.",
    
    ERROR_API_VERSION_DEPRECATED: "This API version is deprecated. Please upgrade to the latest version.",
    ERROR_API_RATE_LIMIT_EXCEEDED: "API rate limit exceeded. Please try again later.",
    ERROR_EXTERNAL_SERVICE_ERROR: "External service error. Please try again later.",
    ERROR_WEBHOOK_DELIVERY_FAILED: "Webhook delivery failed. Please try again later.",
    
    ERROR_LOG_WRITE_FAILED: "Failed to write to log file. Please check system logs.",
    ERROR_LOG_DIRECTORY_CREATION_FAILED: "Failed to create log directory. Please check permissions.",
    ERROR_LOG_FILE_CREATION_FAILED: "Failed to create log file. Please check permissions.",
    ERROR_LOG_ROTATION_FAILED: "Failed to rotate log files. Please check system resources.",
    ERROR_LOG_FORMAT_INVALID: "Invalid log format specified. Please check configuration.",
    ERROR_LOG_LEVEL_INVALID: "Invalid log level specified. Please check configuration."
} 