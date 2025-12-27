"""
Subscription Email Service
Handles loading and rendering subscription-related email templates.
"""

import os
from typing import Optional, Any
from datetime import datetime
from jinja2 import Template


def format_date(date_value) -> str:
    """
    Format date value to string.
    
    Args:
        date_value: Date/datetime value or string
        
    Returns:
        str: Formatted date string
    """
    if date_value is None:
        return "N/A"
    
    if hasattr(date_value, 'strftime'):
        return date_value.strftime('%B %d, %Y')
    
    return str(date_value)


def get_subscription_email_template(
    template_name: str,
    user_name: str,
    plan_name: str,
    subscription: Any,
    error_message: Optional[str] = None,
    old_plan_id: Optional[int] = None,
    card_last_4_digits: Optional[str] = None,
    payment_amount: Optional[float] = None
) -> str:
    """
    Get subscription email template content from HTML file.
    
    Args:
        template_name: Name of the template file (without .html extension)
        user_name: User's name
        plan_name: Plan name
        subscription: Subscription object
        error_message: Error message (optional)
        old_plan_id: Old plan ID (optional)
        card_last_4_digits: Last 4 digits of payment card (optional)
        payment_amount: Total payment amount (optional)
        
    Returns:
        str: Rendered HTML email content
    """
    try:
        template_path = os.path.join(
            os.path.dirname(__file__),
            '..',
            'templates',
            'emails',
            f"{template_name}.html"
        )
        
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as file:
            template_content = file.read()
        
        template = Template(template_content)
        
        billing_cycle = subscription.billing_cycle if hasattr(subscription, 'billing_cycle') else 'N/A'
        if billing_cycle and isinstance(billing_cycle, str):
            billing_cycle = billing_cycle.title()
        
        period_start = format_date(
            subscription.current_period_start if hasattr(subscription, 'current_period_start') else None
        )
        period_end = format_date(
            subscription.current_period_end if hasattr(subscription, 'current_period_end') else None
        )
        
        days_remaining = None
        if hasattr(subscription, 'days_remaining'):
            days_remaining = subscription.days_remaining
        elif template_name == "payment_reminder":
            days_remaining = "a few"
        
        payment_amount_formatted = None
        if payment_amount is not None:
            payment_amount_formatted = f"${payment_amount:.2f}"
        
        render_context = {
            "user_name": user_name,
            "plan_name": plan_name,
            "billing_cycle": billing_cycle,
            "period_start": period_start,
            "period_end": period_end,
            "year": datetime.now().year,
            "error_message": error_message or "Unknown error occurred",
            "days_remaining": days_remaining or "a few",
            "card_last_4_digits": card_last_4_digits,
            "payment_amount": payment_amount_formatted
        }
        
        html_content = template.render(**render_context)
        
        return html_content
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error loading subscription email template {template_name}: {str(e)}")
        
        return f"""
        <html>
        <body>
            <h2>Subscription Update</h2>
            <p>Hi {user_name},</p>
            <p>Your subscription to {plan_name} has been updated.</p>
            <p>© {datetime.now().year} Midora AI. All rights reserved.</p>
        </body>
        </html>
        """

