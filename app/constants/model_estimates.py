"""
Subscription Plans and Model Estimates Constants
Contains subscription plan data with AI model estimates
Model names are mapped to api_model_name format from model_constants.py
"""

SUBSCRIPTION_PLANS = [
    {
        "id": "free",
        "name": "Free",
        "tier": 0,
        "pricing": {
            "monthly": 0.00,
            "annual": 0.00,
            "annual_monthly_equivalent": 0.00,
            "discount_percentage": 0
        },
        "credits": {
            "monthly_allocation": 750000,
            "bonus_on_signup": 100000,
            "rollover": False
        },
        "features": {
            "file_storage_gb": 0.5,
            "vector_storage_entries": 2500,
            "message_history_days": 7,
            "all_models_access": False,
            "priority_support": False,
            "support_type": None,
            "api_access": "none",
            "team_features": {
                "enabled": False,
                "max_users": 1
            },
            "custom_model_training": False
        },
        "model_estimates": {
            "gpt-3.5-turbo": 7500,
            "gpt-4o-mini": 1000,
            "gpt-4o": 60,
            "claude-3-5-sonnet-latest": 45,
            "claude-3-5-haiku-latest": 135,
            "gemini-2.5-flash": 1575,
            "gemini-2.5-flash-lite": 3750,
            "gemini-2.5-pro": 75,
            "deepseek-chat": 570,
            "deepseek-reasoner": 285
        }
    },
    {
        "id": "light",
        "name": "Light",
        "tier": 1,
        "pricing": {
            "monthly": 11.99,
            "annual": 107.88,
            "annual_monthly_equivalent": 8.99,
            "discount_percentage": 25
        },
        "credits": {
            "monthly_allocation": 5500000,
            "bonus_on_signup": 0,
            "rollover": False
        },
        "features": {
            "file_storage_gb": 1.5,
            "vector_storage_entries": 7500,
            "message_history_days": 90,
            "all_models_access": True,
            "priority_support": True,
            "support_type": "email_48h",
            "api_access": "none",
            "team_features": {
                "enabled": False,
                "max_users": 1
            },
            "custom_model_training": False
        },
        "model_estimates": {
            "gpt-3.5-turbo": 55000,
            "gpt-4o-mini": 7700,
            "gpt-4o": 440,
            "claude-3-5-sonnet-latest": 330,
            "claude-3-5-haiku-latest": 990,
            "gemini-2.5-flash": 11550,
            "gemini-2.5-flash-lite": 27500,
            "gemini-2.5-pro": 550,
            "deepseek-chat": 4180,
            "deepseek-reasoner": 2090
        }
    },
    {
        "id": "core",
        "name": "Core",
        "tier": 2,
        "most_popular": True,
        "pricing": {
            "monthly": 22.49,
            "annual": 215.88,
            "annual_monthly_equivalent": 17.99,
            "discount_percentage": 25
        },
        "credits": {
            "monthly_allocation": 15000000,
            "bonus_on_signup": 0,
            "rollover": False
        },
        "features": {
            "file_storage_gb": 3.0,
            "vector_storage_entries": 15000,
            "message_history_days": None,
            "all_models_access": True,
            "priority_support": True,
            "support_type": "email_24h",
            "api_access": "limited",
            "team_features": {
                "enabled": True,
                "max_users": 3
            },
            "custom_model_training": False
        },
        "model_estimates": {
            "gpt-3.5-turbo": 150000,
            "gpt-4o-mini": 21000,
            "gpt-4o": 1200,
            "claude-3-5-sonnet-latest": 900,
            "claude-3-5-haiku-latest": 2700,
            "gemini-2.5-flash": 31500,
            "gemini-2.5-flash-lite": 75000,
            "gemini-2.5-pro": 1500,
            "deepseek-chat": 11400,
            "deepseek-reasoner": 5700
        }
    },
    {
        "id": "power",
        "name": "Power",
        "tier": 3,
        "pricing": {
            "monthly": 44.99,
            "annual": 431.88,
            "annual_monthly_equivalent": 35.99,
            "discount_percentage": 25
        },
        "credits": {
            "monthly_allocation": 35000000,
            "bonus_on_signup": 0,
            "rollover": False
        },
        "features": {
            "file_storage_gb": 6.0,
            "vector_storage_entries": 30000,
            "message_history_days": None,
            "all_models_access": True,
            "priority_support": True,
            "support_type": "chat_2h",
            "api_access": "full",
            "team_features": {
                "enabled": True,
                "max_users": 10
            },
            "custom_model_training": False
        },
        "model_estimates": {
            "gpt-3.5-turbo": 350000,
            "gpt-4o-mini": 49000,
            "gpt-4o": 2800,
            "claude-3-5-sonnet-latest": 2100,
            "claude-3-5-haiku-latest": 6300,
            "gemini-2.5-flash": 73500,
            "gemini-2.5-flash-lite": 175000,
            "gemini-2.5-pro": 3500,
            "deepseek-chat": 26600,
            "deepseek-reasoner": 13300
        }
    },
    {
        "id": "power_plus",
        "name": "Power+",
        "tier": 4,
        "pricing": {
            "monthly": 71.99,
            "annual": 755.88,
            "annual_monthly_equivalent": 62.99,
            "discount_percentage": 25,
            "note": "Starting price - Custom quotes available"
        },
        "credits": {
            "monthly_allocation": 50000000,
            "bonus_on_signup": 0,
            "rollover": True,
            "custom": True
        },
        "features": {
            "file_storage_gb": 10.0,
            "vector_storage_entries": 50000,
            "message_history_days": None,
            "all_models_access": True,
            "priority_support": True,
            "support_type": "dedicated",
            "api_access": "unlimited",
            "team_features": {
                "enabled": True,
                "max_users": None
            },
            "custom_model_training": True,
            "beta_access": True,
            "dedicated_account_manager": True,
            "sla_guarantee": True
        },
        "model_estimates": {
            "note": "Custom usage patterns - estimates scale with allocation",
            "gpt-3.5-turbo": "Unlimited",
            "gpt-4o-mini": 70000,
            "gpt-4o": 4000,
            "claude-3-5-sonnet-latest": 3000,
            "claude-3-5-haiku-latest": 9000,
            "gemini-2.5-flash": 105000,
            "gemini-2.5-flash-lite": 250000,
            "gemini-2.5-pro": 5000,
            "deepseek-chat": 38000,
            "deepseek-reasoner": 19000
        }
    }
]

