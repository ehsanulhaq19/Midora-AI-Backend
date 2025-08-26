from sqlalchemy.orm import Session
from app.models.custom_plan_rule import CustomPlanRule
from app.schemas.custom_plan_rule import CustomPlanRuleCreate, CustomPlanRuleUpdate
from typing import Optional, List
from app.services.uuid_service import uuid_service

class CustomPlanRuleRepository:
    """
    Repository class for custom plan rule-related database operations.
    
    This repository handles all database interactions for custom plan rule management,
    including CRUD operations and rule-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize CustomPlanRuleRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_custom_plan_rule(self, rule_data: CustomPlanRuleCreate) -> CustomPlanRule:
        """
        Create a new custom plan rule.
        
        Args:
            rule_data: Custom plan rule creation data
            
        Returns:
            CustomPlanRule: Created custom plan rule object
        """
        rule = CustomPlanRule(
            min_price=rule_data.min_price,
            max_price=rule_data.max_price,
            suggested_plan_id=rule_data.suggested_plan_id
        )
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def get_rule_by_id(self, rule_id: int) -> Optional[CustomPlanRule]:
        """
        Get custom plan rule by ID.
        
        Args:
            rule_id: Rule ID
            
        Returns:
            Optional[CustomPlanRule]: Custom plan rule object if found, None otherwise
        """
        return self.db.query(CustomPlanRule).filter(CustomPlanRule.id == rule_id).first()

    def get_rule_by_uuid(self, encoded_uuid: str) -> Optional[CustomPlanRule]:
        """
        Get custom plan rule by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[CustomPlanRule]: Custom plan rule object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(CustomPlanRule).filter(CustomPlanRule.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_rule_by_price_range(self, price: float) -> Optional[CustomPlanRule]:
        """
        Get custom plan rule that matches the given price range.
        
        Args:
            price: Price to check against rule ranges
            
        Returns:
            Optional[CustomPlanRule]: Matching custom plan rule if found, None otherwise
        """
        return self.db.query(CustomPlanRule).filter(
            CustomPlanRule.min_price <= price,
            CustomPlanRule.max_price >= price
        ).first()

    def get_all_rules(self, skip: int = 0, limit: int = 100) -> List[CustomPlanRule]:
        """
        Get all custom plan rules with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[CustomPlanRule]: List of custom plan rule objects
        """
        return self.db.query(CustomPlanRule).order_by(CustomPlanRule.min_price).offset(skip).limit(limit).all()

    def update_custom_plan_rule(self, rule_id: int, rule_data: CustomPlanRuleUpdate) -> Optional[CustomPlanRule]:
        """
        Update an existing custom plan rule.
        
        Args:
            rule_id: Rule ID to update
            rule_data: Custom plan rule update data
            
        Returns:
            Optional[CustomPlanRule]: Updated custom plan rule object if found, None otherwise
        """
        rule = self.get_rule_by_id(rule_id)
        if not rule:
            return None
        
        update_data = rule_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(rule, field, value)
        
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def delete_custom_plan_rule(self, rule_id: int) -> bool:
        """
        Delete a custom plan rule.
        
        Args:
            rule_id: Rule ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        rule = self.get_rule_by_id(rule_id)
        if not rule:
            return False
        
        self.db.delete(rule)
        self.db.commit()
        return True

    def get_rules_by_suggested_plan(self, suggested_plan_id: int) -> List[CustomPlanRule]:
        """
        Get all rules that suggest a specific plan.
        
        Args:
            suggested_plan_id: Plan ID to search for
            
        Returns:
            List[CustomPlanRule]: List of custom plan rule objects
        """
        return self.db.query(CustomPlanRule).filter(
            CustomPlanRule.suggested_plan_id == suggested_plan_id
        ).all() 