"""
Subscription Plans Constants
Contains all subscription plan definitions, limits, and configurations
"""

# Subscription plan tiers
SUBSCRIPTION_PLANS = {
    "LITE": "lite",
    "CORE": "core", 
    "POWER": "power",
    "POWER_PLUS": "power_plus",
    "CUSTOM": "custom"
}

# Plan limits and configurations
PLAN_LIMITS = {
    "lite": {
        "monthly_limit": 10.0,
        "max_tokens_per_query": 4000,
        "daily_queries": 50,
        "description": "Basic plan for light usage",
        "features": ["Basic AI generation", "Standard support", "Email support"]
    },
    "core": {
        "monthly_limit": 25.0,
        "max_tokens_per_query": 8000,
        "daily_queries": 150,
        "description": "Standard plan for regular usage",
        "features": ["Enhanced AI generation", "Priority support", "Email & chat support"]
    },
    "power": {
        "monthly_limit": 50.0,
        "max_tokens_per_query": 16000,
        "daily_queries": 500,
        "description": "Professional plan for heavy usage",
        "features": ["Advanced AI generation", "Premium support", "Priority response", "API access"]
    },
    "power_plus": {
        "monthly_limit": 100.0,
        "max_tokens_per_query": 32000,
        "daily_queries": 1000,
        "description": "Enterprise plan for high-volume usage",
        "features": ["Enterprise AI generation", "Dedicated support", "Custom integrations", "SLA guarantee"]
    },
    "custom": {
        "monthly_limit": 500.0,
        "max_tokens_per_query": 64000,
        "daily_queries": 5000,
        "description": "Custom plan for unlimited usage",
        "features": ["Unlimited AI generation", "Dedicated account manager", "Custom solutions", "White-label options"]
    }
}

# Plan pricing information
PLAN_PRICING = {
    "lite": {
        "monthly_price": 9.99,
        "yearly_price": 99.99,
        "currency": "USD"
    },
    "core": {
        "monthly_price": 24.99,
        "yearly_price": 249.99,
        "currency": "USD"
    },
    "power": {
        "monthly_price": 49.99,
        "yearly_price": 499.99,
        "currency": "USD"
    },
    "power_plus": {
        "monthly_price": 99.99,
        "yearly_price": 999.99,
        "currency": "USD"
    },
    "custom": {
        "monthly_price": 499.99,
        "yearly_price": 4999.99,
        "currency": "USD"
    }
}

# Plan upgrade/downgrade rules
PLAN_RULES = {
    "upgrade_allowed": True,
    "downgrade_allowed": True,
    "proration_enabled": True,
    "trial_days": 7,
    "grace_period_days": 3
}

# Usage tracking configuration
USAGE_CONFIG = {
    "reset_frequency": "monthly",
    "tracking_granularity": "daily",
    "alert_thresholds": {
        "warning": 0.75,  # 75% of plan limit
        "critical": 0.90,  # 90% of plan limit
        "exceeded": 1.0    # 100% of plan limit
    }
} 