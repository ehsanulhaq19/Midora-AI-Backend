"""
Subscription Data Seeding Command
Handles subscription data seeding during application startup
"""

import logging
from sqlalchemy.orm import Session
from typing import Dict, Any
from decimal import Decimal
from datetime import date
from app.core.database import SessionLocal
from app.services.plan_service import PlanService
from app.services.plan_allowance_service import PlanAllowanceService
from app.services.custom_plan_pricing_service import CustomPlanPricingService
from app.services.custom_plan_rule_service import CustomPlanRuleService
from app.schemas.plan import PlanCreate
from app.schemas.plan_allowance import PlanAllowanceCreate
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate
from app.schemas.custom_plan_rule import CustomPlanRuleCreate
from app.utils.response_handler import create_legacy_error_response as create_error_response

logger = logging.getLogger(__name__)

def seed_subscription_data_command():
    """
    Seed subscription data on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        subscription_seeder = SubscriptionDataSeeder(db)
        
        result = subscription_seeder.seed_subscription_data()
        
        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"Subscription data seeding: {result.get('message')}")
            logger.info(f"Created {data.get('plans_created', 0)} plans, "
                       f"{data.get('allowances_created', 0)} allowances, "
                       f"{data.get('pricing_created', 0)} pricing configs, "
                       f"{data.get('rules_created', 0)} rules")
        else:
            logger.error(f"Subscription data seeding failed: {result.get('error', {}).get('message', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"Error during subscription data seeding: {e}")
    finally:
        db.close()


class SubscriptionDataSeeder:
    """
    Class for seeding subscription data on application startup.
    
    This class handles the creation of predefined subscription plans, allowances,
    custom plan pricing, and abuse prevention rules during application initialization.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionDataSeeder with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.plan_service = PlanService(db)
        self.allowance_service = PlanAllowanceService(db)
        self.pricing_service = CustomPlanPricingService(db)
        self.rule_service = CustomPlanRuleService(db)

    def seed_subscription_data(self) -> Dict[str, Any]:
        """
        Seed the database with predefined subscription plans and configurations.
        
        Returns:
            Dict containing success status and seeding results
        """
        try:
            results = {
                "plans_created": 0,
                "allowances_created": 0,
                "pricing_created": 0,
                "rules_created": 0,
                "errors": []
            }
            
            # Create predefined plans
            plans_result = self._create_predefined_plans()
            if plans_result["success"]:
                results["plans_created"] = plans_result["data"]["plans_created"]
                results["allowances_created"] = plans_result["data"]["allowances_created"]
            else:
                results["errors"].append(f"Plans creation failed: {plans_result.get('error', {}).get('message', 'Unknown error')}")
            
            # Create custom plan pricing
            pricing_result = self._create_custom_plan_pricing()
            if pricing_result["success"]:
                results["pricing_created"] = pricing_result["data"]["pricing_created"]
            else:
                results["errors"].append(f"Pricing creation failed: {pricing_result.get('error', {}).get('message', 'Unknown error')}")
            
            # Create custom plan rules
            rules_result = self._create_custom_plan_rules()
            if rules_result["success"]:
                results["rules_created"] = rules_result["data"]["rules_created"]
            else:
                results["errors"].append(f"Rules creation failed: {rules_result.get('error', {}).get('message', 'Unknown error')}")
            
            if results["errors"]:
                return {
                    "success": False,
                    "data": results,
                    "message": "Subscription data seeding completed with errors"
                }
            
            return {
                "success": True,
                "data": results,
                "message": "Subscription data seeded successfully"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to seed subscription data: {str(e)}"
            )

    def _create_predefined_plans(self) -> Dict[str, Any]:
        """
        Create predefined subscription plans and their allowances.
        
        Returns:
            Dict containing success status and creation results
        """
        try:
            plans_created = 0
            allowances_created = 0
            
            # Define predefined plans
            predefined_plans = [
                {
                    "name": "Lite",
                    "price_monthly": Decimal("15.00"),
                    "price_yearly": Decimal("150.00"),
                    "is_custom": False,
                    "allowance": {
                        "standard_messages": 4000,
                        "upm_messages": 250,
                        "images": 5,
                        "audio_minutes": 2,
                        "doc_pages": 50
                    }
                },
                {
                    "name": "Core",
                    "price_monthly": Decimal("29.00"),
                    "price_yearly": Decimal("290.00"),
                    "is_custom": False,
                    "allowance": {
                        "standard_messages": 6000,
                        "upm_messages": 400,
                        "images": 20,
                        "audio_minutes": 10,
                        "doc_pages": 200
                    }
                },
                {
                    "name": "Power",
                    "price_monthly": Decimal("49.00"),
                    "price_yearly": Decimal("490.00"),
                    "is_custom": False,
                    "allowance": {
                        "standard_messages": 10000,
                        "upm_messages": 600,
                        "images": 50,
                        "audio_minutes": 30,
                        "doc_pages": 1000
                    }
                },
                {
                    "name": "Power+",
                    "price_monthly": Decimal("69.00"),
                    "price_yearly": Decimal("690.00"),
                    "is_custom": False,
                    "allowance": {
                        "standard_messages": 15000,
                        "upm_messages": 800,
                        "images": 100,
                        "audio_minutes": 60,
                        "doc_pages": 5000
                    }
                },
                {
                    "name": "Custom",
                    "price_monthly": Decimal("0.00"),  # Custom plans have dynamic pricing
                    "price_yearly": Decimal("0.00"),
                    "is_custom": True,
                    "allowance": {
                        "standard_messages": 0,  # Unlimited for custom plans
                        "upm_messages": 0,
                        "images": 0,
                        "audio_minutes": 0,
                        "doc_pages": 0
                    }
                }
            ]
            
            # Create plans and allowances
            for plan_data in predefined_plans:
                # Check if plan already exists
                existing_plan = self.plan_service.plan_repo.get_plan_by_name(plan_data["name"])
                if existing_plan:
                    continue  # Skip if plan already exists
                
                # Create plan
                plan_create_data = PlanCreate(
                    name=plan_data["name"],
                    price_monthly=plan_data["price_monthly"],
                    price_yearly=plan_data["price_yearly"],
                    is_custom=plan_data["is_custom"]
                )
                
                plan_result = self.plan_service.create_plan(plan_create_data)
                if not plan_result["success"]:
                    continue
                
                plans_created += 1
                plan = plan_result["data"]
                
                # Create allowance for the plan
                allowance_create_data = PlanAllowanceCreate(
                    plan_id=plan.id,
                    standard_messages=plan_data["allowance"]["standard_messages"],
                    upm_messages=plan_data["allowance"]["upm_messages"],
                    images=plan_data["allowance"]["images"],
                    audio_minutes=plan_data["allowance"]["audio_minutes"],
                    doc_pages=plan_data["allowance"]["doc_pages"]
                )
                
                allowance_result = self.allowance_service.create_plan_allowance(allowance_create_data)
                if allowance_result["success"]:
                    allowances_created += 1
            
            return {
                "success": True,
                "data": {
                    "plans_created": plans_created,
                    "allowances_created": allowances_created
                },
                "message": f"Created {plans_created} plans and {allowances_created} allowances"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create predefined plans: {str(e)}"
            )

    def _create_custom_plan_pricing(self) -> Dict[str, Any]:
        """
        Create custom plan pricing configuration.
        
        Returns:
            Dict containing success status and creation results
        """
        try:
            # Check if pricing already exists
            existing_pricing = self.pricing_service.pricing_repo.get_latest_pricing()
            if existing_pricing:
                return {
                    "success": True,
                    "data": {"pricing_created": 0},
                    "message": "Custom plan pricing already exists"
                }
            
            # Create custom plan pricing
            pricing_data = CustomPlanPricingCreate(
                price_per_sm=Decimal("0.005"),
                price_per_upm=Decimal("0.05"),
                price_per_image=Decimal("0.02"),
                price_per_audio=Decimal("0.01"),
                price_per_doc=Decimal("0.002"),
                min_monthly_fee=Decimal("15.00")
            )
            
            pricing_result = self.pricing_service.create_custom_plan_pricing(pricing_data)
            if not pricing_result["success"]:
                return pricing_result
            
            return {
                "success": True,
                "data": {"pricing_created": 1},
                "message": "Custom plan pricing created successfully"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create custom plan pricing: {str(e)}"
            )

    def _create_custom_plan_rules(self) -> Dict[str, Any]:
        """
        Create custom plan abuse prevention rules.
        
        Returns:
            Dict containing success status and creation results
        """
        try:
            rules_created = 0
            
            # Get plan IDs for rules
            lite_plan = self.plan_service.plan_repo.get_plan_by_name("Lite")
            core_plan = self.plan_service.plan_repo.get_plan_by_name("Core")
            power_plan = self.plan_service.plan_repo.get_plan_by_name("Power")
            
            if not lite_plan or not core_plan or not power_plan:
                return create_error_response(
                    "PLAN_NOT_FOUND",
                    "Required plans (Lite, Core, Power) not found for creating rules"
                )
            
            # Define custom plan rules
            custom_plan_rules = [
                {
                    "min_price": Decimal("15.00"),
                    "max_price": Decimal("29.00"),
                    "suggested_plan_id": lite_plan.id
                },
                {
                    "min_price": Decimal("29.00"),
                    "max_price": Decimal("49.00"),
                    "suggested_plan_id": core_plan.id
                },
                {
                    "min_price": Decimal("49.00"),
                    "max_price": Decimal("69.00"),
                    "suggested_plan_id": power_plan.id
                }
            ]
            
            # Create rules
            for rule_data in custom_plan_rules:
                # Check if rule already exists for this price range
                existing_rule = self.rule_service.rule_repo.get_rule_by_price_range(
                    float(rule_data["min_price"])
                )
                if existing_rule:
                    continue  # Skip if rule already exists
                
                rule_create_data = CustomPlanRuleCreate(
                    min_price=rule_data["min_price"],
                    max_price=rule_data["max_price"],
                    suggested_plan_id=rule_data["suggested_plan_id"]
                )
                
                rule_result = self.rule_service.create_custom_plan_rule(rule_create_data)
                if rule_result["success"]:
                    rules_created += 1
            
            return {
                "success": True,
                "data": {"rules_created": rules_created},
                "message": f"Created {rules_created} custom plan rules"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create custom plan rules: {str(e)}"
            ) 