"""
Report type and sub-type constants for the reporting system.

This module contains all available report types, their sub-types, and related metadata.
Used by report generation services and API endpoints.
"""

REPORT_TYPE_USER_ACCOUNT = "user_account"
REPORT_TYPE_SUBSCRIPTION_REVENUE = "subscription_revenue"
REPORT_TYPE_AI_USAGE = "ai_usage"
REPORT_TYPE_COST_PROFITABILITY = "cost_profitability"
REPORT_TYPE_GROWTH_PRODUCT = "growth_product"

REPORT_SUB_TYPE_USER_GROWTH = "user_growth"
REPORT_SUB_TYPE_ACTIVE_VS_INACTIVE_USERS = "active_vs_inactive_users"
REPORT_SUB_TYPE_USER_TYPE_BREAKDOWN = "user_type_breakdown"

REPORT_SUB_TYPE_SUBSCRIPTION_OVERVIEW = "subscription_overview"
REPORT_SUB_TYPE_REVENUE_REPORT = "revenue_report"
REPORT_SUB_TYPE_MRR_ARR = "mrr_arr"
REPORT_SUB_TYPE_PAYMENT_FAILURES = "payment_failures"

REPORT_SUB_TYPE_OVERALL_AI_USAGE = "overall_ai_usage"
REPORT_SUB_TYPE_MODEL_WISE_USAGE = "model_wise_usage"
REPORT_SUB_TYPE_USER_WISE_CONSUMPTION = "user_wise_consumption"
REPORT_SUB_TYPE_CATEGORY_WISE_USAGE = "category_wise_usage"

REPORT_SUB_TYPE_AI_COST_REPORT = "ai_cost_report"
REPORT_SUB_TYPE_HIGH_COST_USERS = "high_cost_users"

REPORT_SUB_TYPE_CONVERSION_FUNNEL = "conversion_funnel"
REPORT_SUB_TYPE_RETENTION_ANALYSIS = "retention_analysis"

REPORT_DETAILS = {
    REPORT_TYPE_USER_ACCOUNT: {
        "label": "User Account Reports",
        "description": "Reports related to user account metrics and growth",
        "sub_types": [
            {
                "sub_type": REPORT_SUB_TYPE_USER_GROWTH,
                "label": "User Growth",
                "description": "Counts of new, active, churned, and reactivated users grouped by time interval"
            },
            {
                "sub_type": REPORT_SUB_TYPE_ACTIVE_VS_INACTIVE_USERS,
                "label": "Active vs Inactive Users",
                "description": "Users segmented by last_activity_at threshold (7/30/90 days)"
            },
            {
                "sub_type": REPORT_SUB_TYPE_USER_TYPE_BREAKDOWN,
                "label": "User Type Breakdown",
                "description": "User classification based on subscription_status and plan_type"
            }
        ]
    },
    REPORT_TYPE_SUBSCRIPTION_REVENUE: {
        "label": "Subscription Revenue Reports",
        "description": "Reports related to subscriptions and revenue metrics",
        "sub_types": [
            {
                "sub_type": REPORT_SUB_TYPE_SUBSCRIPTION_OVERVIEW,
                "label": "Subscription Overview",
                "description": "Active, new, renewed, cancelled, and expired subscriptions by plan"
            },
            {
                "sub_type": REPORT_SUB_TYPE_REVENUE_REPORT,
                "label": "Revenue Report",
                "description": "Aggregated payments and net revenue grouped by date and plan"
            },
            {
                "sub_type": REPORT_SUB_TYPE_MRR_ARR,
                "label": "MRR/ARR",
                "description": "Recurring revenue calculations derived from active subscriptions"
            },
            {
                "sub_type": REPORT_SUB_TYPE_PAYMENT_FAILURES,
                "label": "Payment Failures",
                "description": "Failed, refunded, and chargeback payment events"
            }
        ]
    },
    REPORT_TYPE_AI_USAGE: {
        "label": "AI Usage Reports",
        "description": "Reports related to AI model usage and consumption",
        "sub_types": [
            {
                "sub_type": REPORT_SUB_TYPE_OVERALL_AI_USAGE,
                "label": "Overall AI Usage",
                "description": "Total prompts, completions, input/output tokens over time"
            },
            {
                "sub_type": REPORT_SUB_TYPE_MODEL_WISE_USAGE,
                "label": "Model Wise Usage",
                "description": "Requests, tokens, and cost grouped by ai_provider and model"
            },
            {
                "sub_type": REPORT_SUB_TYPE_USER_WISE_CONSUMPTION,
                "label": "User Wise Consumption",
                "description": "Per-user token usage, request count, quota usage, and overages"
            },
            {
                "sub_type": REPORT_SUB_TYPE_CATEGORY_WISE_USAGE,
                "label": "Category Wise Usage",
                "description": "AI usage grouped by category (chat, blog, code, etc.)"
            }
        ]
    },
    REPORT_TYPE_COST_PROFITABILITY: {
        "label": "Cost & Profitability Reports",
        "description": "Reports related to cost analysis and profitability metrics",
        "sub_types": [
            {
                "sub_type": REPORT_SUB_TYPE_AI_COST_REPORT,
                "label": "AI Cost Report",
                "description": "Token cost aggregation per provider, model, user, and plan"
            },
            {
                "sub_type": REPORT_SUB_TYPE_HIGH_COST_USERS,
                "label": "High Cost Users",
                "description": "Users where AI cost exceeds revenue or defined thresholds"
            }
        ]
    },
    REPORT_TYPE_GROWTH_PRODUCT: {
        "label": "Growth & Product Reports",
        "description": "Reports related to product growth and user retention",
        "sub_types": [
            {
                "sub_type": REPORT_SUB_TYPE_CONVERSION_FUNNEL,
                "label": "Conversion Funnel",
                "description": "User progression from signup to paid subscription"
            },
            {
                "sub_type": REPORT_SUB_TYPE_RETENTION_ANALYSIS,
                "label": "Retention Analysis",
                "description": "Cohort-based retention metrics (Day 1, 7, 30)"
            }
        ]
    }
}

def get_report_types():
    """
    Get all available report types.
    
    Returns:
        list: List of report type keys
    """
    return list(REPORT_DETAILS.keys())


def get_report_sub_types(report_type):
    """
    Get sub-types for a specific report type.
    
    Args:
        report_type (str): The report type
        
    Returns:
        list: List of sub-types for the report type, or empty list if type not found
    """
    if report_type not in REPORT_DETAILS:
        return []
    return [sub["sub_type"] for sub in REPORT_DETAILS[report_type]["sub_types"]]


def validate_report_type_and_sub_type(report_type, report_sub_type):
    """
    Validate if the combination of report_type and report_sub_type is valid.
    
    Args:
        report_type (str): The report type
        report_sub_type (str): The report sub-type
        
    Returns:
        bool: True if valid combination, False otherwise
    """
    if report_type not in REPORT_DETAILS:
        return False
    
    valid_sub_types = get_report_sub_types(report_type)
    return report_sub_type in valid_sub_types

